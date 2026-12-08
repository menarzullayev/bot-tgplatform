"""Telegram initData HMAC validatsiya + JWT testlari (credential'siz, toza kripto)."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import jwt
import pytest

from tgplatform.presentation.api.auth.initdata import (
    InitDataError,
    issue_jwt,
    validate_init_data,
    verify_jwt,
)

FAKE_BOT_TOKEN = "123456:FAKE_TEST_TOKEN_abcdef"


def _make_init_data(bot_token: str, fields: dict[str, str]) -> str:
    """Telegram algoritmi bo'yicha haqiqiy imzolangan initData yasaydi (test uchun)."""
    check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    h = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode({**fields, "hash": h})


def _valid_fields() -> dict[str, str]:
    return {
        "auth_date": str(int(time.time())),
        "query_id": "AAH_test",
        "user": json.dumps({"id": 777, "first_name": "Test", "username": "tester"}),
    }


def test_valid_init_data_passes() -> None:
    init_data = _make_init_data(FAKE_BOT_TOKEN, _valid_fields())
    result = validate_init_data(init_data, FAKE_BOT_TOKEN)
    assert result["user"]["id"] == 777
    assert result["user"]["username"] == "tester"


def test_tampered_hash_rejected() -> None:
    init_data = _make_init_data(FAKE_BOT_TOKEN, _valid_fields())
    tampered = init_data.replace("query_id=AAH_test", "query_id=HACKED")
    with pytest.raises(InitDataError):
        validate_init_data(tampered, FAKE_BOT_TOKEN)


def test_wrong_bot_token_rejected() -> None:
    init_data = _make_init_data(FAKE_BOT_TOKEN, _valid_fields())
    with pytest.raises(InitDataError):
        validate_init_data(init_data, "999:OTHER_TOKEN")


def test_stale_auth_date_rejected() -> None:
    fields = _valid_fields()
    fields["auth_date"] = str(int(time.time()) - 90_000)  # > 24h
    init_data = _make_init_data(FAKE_BOT_TOKEN, fields)
    with pytest.raises(InitDataError):
        validate_init_data(init_data, FAKE_BOT_TOKEN)


def test_jwt_round_trip() -> None:
    token = issue_jwt(tenant_id=5, user_id=777, role="owner")
    payload = verify_jwt(token)
    assert payload["tenant_id"] == 5
    assert payload["user_id"] == 777
    assert payload["role"] == "owner"


def test_jwt_tampered_rejected() -> None:
    token = issue_jwt(tenant_id=5, user_id=777, role="owner")
    with pytest.raises(jwt.InvalidTokenError):
        verify_jwt(token + "x")
