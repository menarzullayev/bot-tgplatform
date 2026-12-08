"""Transport contract of ``call_raw``, checked against a real local HTTP server.

The tests do not depend on the HTTP library behind ``call_raw``.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from tgplatform.shared.raw_api import telegram as raw

TOKEN = "123456:SECRET-token-value"
Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]


@pytest.fixture
async def serve(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[Callable[[Handler], Awaitable[list[dict[str, Any]]]]]:
    servers: list[TestServer] = []

    async def start(handler: Handler) -> list[dict[str, Any]]:
        seen: list[dict[str, Any]] = []

        async def record(request: web.Request) -> web.StreamResponse:
            seen.append(
                {
                    "method": request.method,
                    "path": request.path,
                    "type": request.content_type,
                    "body": await request.read(),
                }
            )
            return await handler(request)

        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", record)
        server = TestServer(app)
        await server.start_server()
        servers.append(server)
        monkeypatch.setattr(raw, "_API_BASE", str(server.make_url("")).rstrip("/"))
        return seen

    yield start
    for server in servers:
        await server.close()


def reply(payload: Any = None, *, status: int = 200, text: str | None = None) -> Handler:
    async def handler(_request: web.Request) -> web.StreamResponse:
        body = json.dumps(payload) if text is None else text
        # deliberately not application/json: the client must not depend on the content type
        return web.Response(status=status, text=body, content_type="text/plain")

    return handler


async def failure(**kwargs: Any) -> raw.TelegramRawAPIError:
    with pytest.raises(raw.TelegramRawAPIError) as err:
        await raw.call_raw(TOKEN, "sendMessage", {"chat_id": 1}, **kwargs)
    assert "SECRET" not in str(err.value)
    assert err.value.method == "sendMessage"
    return err.value


async def test_request_shape_and_dict_result(serve: Any) -> None:
    seen = await serve(reply({"ok": True, "result": {"message_id": 7}}))
    result = await raw.call_raw(TOKEN, "sendMessage", {"chat_id": 1, "text": "salom ü"})
    assert result == {"message_id": 7}
    assert len(seen) == 1
    assert seen[0]["method"] == "POST"
    assert seen[0]["path"] == f"/bot{TOKEN}/sendMessage"
    assert seen[0]["type"] == "application/json"
    assert json.loads(seen[0]["body"]) == {"chat_id": 1, "text": "salom ü"}


@pytest.mark.parametrize("value", [True, [1, 2], None, "x"])
async def test_non_dict_result_is_wrapped(serve: Any, value: Any) -> None:
    await serve(reply({"ok": True, "result": value}))
    assert await raw.call_raw(TOKEN, "sendMessage", {}) == {"result": value}


async def test_api_error_carries_description_and_code(serve: Any) -> None:
    await serve(
        reply(
            {"ok": False, "error_code": 400, "description": "Bad Request: chat not found"},
            status=400,
        )
    )
    err = await failure()
    assert err.error_code == 400
    assert "chat not found" in str(err)


async def test_not_json_reports_http_status(serve: Any) -> None:
    await serve(reply(status=502, text="<html>bad gateway</html>"))
    err = await failure()
    assert err.error_code == 502
    assert "502" in str(err)


async def test_empty_body_is_a_parse_error(serve: Any) -> None:
    await serve(reply(status=500, text=""))
    err = await failure()
    assert err.error_code == 500
    assert "JSON" in str(err)


async def test_redirect_is_not_followed(serve: Any) -> None:
    async def handler(_request: web.Request) -> web.StreamResponse:
        return web.Response(status=307, headers={"Location": "/elsewhere"})

    seen = await serve(handler)
    err = await failure()
    assert err.error_code == 307
    assert [s["path"] for s in seen] == [f"/bot{TOKEN}/sendMessage"]


async def test_timeout_is_a_transport_error(serve: Any) -> None:
    async def slow(_request: web.Request) -> web.StreamResponse:
        await asyncio.sleep(1.0)
        return web.Response(text="late")

    await serve(slow)
    err = await failure(request_timeout=0.2)
    assert "transport" in str(err)
    assert err.error_code is None


async def test_connection_refused_is_a_transport_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(raw, "_API_BASE", "http://127.0.0.1:9")
    err = await failure(request_timeout=5.0)
    assert "transport" in str(err)


async def test_dropped_connection_is_a_transport_error(serve: Any) -> None:
    async def drop(request: web.Request) -> web.StreamResponse:
        assert request.transport is not None
        request.transport.close()
        return web.Response()

    await serve(drop)
    assert "transport" in str(await failure())


async def test_invalid_url_error_does_not_leak_the_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(raw, "_API_BASE", "http://")
    assert "transport" in str(await failure())
