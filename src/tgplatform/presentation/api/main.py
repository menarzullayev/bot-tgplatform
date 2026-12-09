"""FastAPI app factory — Mini App + dashboard API.

`create_app()` FastAPI obyektini quradi: lifespan'da `init_engine` (yagona startup
chaqiruvi — import paytida EMAS), CORS, routerlar, `/healthz`. `import`ning o'zi
hech qanday DB/tarmoq chaqiruvini ishga tushirmaydi.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from tgplatform.presentation.api.routers import (
    analytics,
    auth,
    billing,
    content,
    linked_accounts,
    moderation,
    root_platform,
    start_templates,
    telegram_webhook,
    tenants,
)
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.bootstrap import ensure_schema
from tgplatform.shared.db.session import init_engine
from tgplatform.shared.observability.context_asgi import RequestLogContext
from tgplatform.shared.observability.heartbeat import heartbeat_loop, ping
from tgplatform.shared.observability.logging import configure_logging
from tgplatform.shared.observability.probes import (
    ReadyState,
    db_ok,
    minute_checks,
    start_probe_server,
    telegram_check,
)
from tgplatform.shared.observability.sentry import init_sentry


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """App lifespan plus the 127.0.0.1 probes (0008.22) once the engine is up."""
    async with _app_lifespan(app):
        settings = get_settings()
        state = ReadyState()
        runner = None
        if settings.probe_port:
            try:
                runner = await start_probe_server(state, settings.probe_port)
            except OSError as error:
                # A busy probe port is an error to log; the API goes on without the probes.
                logging.getLogger(__name__).error(
                    "probe server not started: port %s busy (%s)",
                    settings.probe_port,
                    type(error).__name__,
                )
        # The API's own heartbeat check, from the same checks as /ready (no key: no pings).
        api_slug = f"{settings.hc_slug}-api" if settings.hc_slug else ""
        api_key = settings.hc_ping_key or None
        api_telegram = telegram_check(settings.master_bot_token)
        if api_key and api_slug:
            await ping(api_key, api_slug, "/start")
        beat = asyncio.create_task(
            heartbeat_loop(
                api_key,
                api_slug,
                on_tick=lambda: minute_checks(state, db_check=db_ok, telegram_check=api_telegram),
            )
        )
        try:
            yield
        finally:
            beat.cancel()
            if runner is not None:
                await runner.cleanup()


@asynccontextmanager
async def _app_lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup: schema (migrate) + DB engine. Webhook rejimida setWebhook."""
    settings = get_settings()
    ensure_schema()
    init_engine(settings.database_url)

    if settings.is_webhook_mode:
        from tgplatform.presentation.bot.application import (
            get_bot_application,
            reset_bot_application,
        )

        bot_app = await get_bot_application()
        app.state.webhook_urls = await bot_app.register_webhooks()
        try:
            yield
        finally:
            await bot_app.shutdown()
            reset_bot_application()
        return

    yield


def create_app() -> FastAPI:
    """API ilovasini quradi va sozlangan FastAPI obyektini qaytaradi."""
    settings = get_settings()
    configure_logging(settings.log_level, log_format=settings.log_format)
    init_sentry(settings.sentry_dsn, settings.sentry_environment)
    app = FastAPI(title="tgplatform API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestLogContext)

    # `allow_credentials=True` + `allow_origins=["*"]` kombinatsiyasi XAVFLI:
    # Starlette har qanday originni reflect qiladi (ACAO: <attacker-origin> + ACAC: true).
    # Auth Bearer JWT orqali (cookie emas) — credentials=False xavfsiz va to'g'ri.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(linked_accounts.router)
    app.include_router(root_platform.router)
    app.include_router(tenants.router)
    app.include_router(start_templates.router)
    app.include_router(content.router)
    app.include_router(analytics.router)
    app.include_router(billing.router)
    app.include_router(moderation.router)
    app.include_router(telegram_webhook.router)

    webapp_dir = Path(__file__).resolve().parents[4] / "webapp"
    assets_dir = webapp_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/app/assets", StaticFiles(directory=str(assets_dir)), name="webapp-assets")

    index_html = webapp_dir / "index.html"

    if index_html.is_file():

        @app.get("/app/{slug}", include_in_schema=False)
        @app.get("/app/{slug}/", include_in_schema=False)
        async def webapp_spa(slug: str) -> FileResponse:
            return FileResponse(index_html)

    accounts_html = webapp_dir / "accounts.html"
    if accounts_html.is_file():

        @app.get("/app/accounts", include_in_schema=False)
        async def webapp_accounts() -> FileResponse:
            return FileResponse(accounts_html)

    @app.get("/healthz", tags=["meta"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(
        "tgplatform.presentation.api.main:create_app",
        factory=True,
        host="0.0.0.0",  # noqa: S104 - container bind; port is published by compose only
        port=8000,
    )
