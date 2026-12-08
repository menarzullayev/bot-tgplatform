"""Pending login flows (QR / phone) — in-memory, dev/single-worker."""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import secrets
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from tgplatform.modules.linked_accounts.infrastructure.models import LinkMethod
from tgplatform.modules.linked_accounts.infrastructure.repo import normalize_phone
from tgplatform.shared.config import get_settings


class LoginStatus(StrEnum):
    PENDING = "pending"
    NEED_PASSWORD = "need_password"  # noqa: S105 - login state label, not a secret
    DONE = "done"
    ERROR = "error"
    EXPIRED = "expired"


@dataclass
class LoginSession:
    login_id: str
    owner_telegram_id: int
    method: LinkMethod
    status: LoginStatus = LoginStatus.PENDING
    qr_url: str | None = None
    phone: str | None = None
    phone_code_hash: str | None = None
    password_hint: str | None = None
    error: str | None = None
    result: dict[str, Any] | None = None
    saved_account_id: int | None = None
    created_at: float = field(default_factory=time.time)
    _task: asyncio.Task[None] | None = field(default=None, repr=False)
    _client: Any = field(default=None, repr=False)
    _qr_login: Any = field(default=None, repr=False)


_PENDING: dict[str, LoginSession] = {}
_TTL_SEC = 600


def _purge_expired() -> None:
    now = time.time()
    dead = [k for k, v in _PENDING.items() if now - v.created_at > _TTL_SEC]
    for k in dead:
        sess = _PENDING.pop(k, None)
        if sess and sess._task and not sess._task.done():
            sess._task.cancel()


def get_login(login_id: str) -> LoginSession | None:
    _purge_expired()
    return _PENDING.get(login_id)


async def _disconnect_client(sess: LoginSession) -> None:
    if sess._client is not None and sess._client.is_connected:
        with contextlib.suppress(Exception):
            await sess._client.disconnect()


async def cancel_login(login_id: str) -> None:
    sess = _PENDING.pop(login_id, None)
    if sess is None:
        return
    if sess._task and not sess._task.done():
        sess._task.cancel()
    await _disconnect_client(sess)


def _client_mod() -> Any:
    return importlib.import_module("pyrogram")


def _make_client(name: str) -> Any:
    settings = get_settings()
    pyrogram = _client_mod()
    return pyrogram.Client(
        name=name,
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        in_memory=True,
    )


def _user_payload(me: Any, phone: str | None) -> dict[str, Any]:
    raw_phone = getattr(me, "phone_number", None) or phone
    phone_norm = normalize_phone(str(raw_phone)) if raw_phone else None
    return {
        "linked_telegram_id": int(me.id),
        "phone": phone_norm,
        "username": getattr(me, "username", None),
        "first_name": getattr(me, "first_name", None),
        "is_premium": bool(getattr(me, "is_premium", False)),
    }


async def start_qr_login(owner_telegram_id: int) -> LoginSession:
    _purge_expired()
    login_id = secrets.token_urlsafe(16)
    sess = LoginSession(
        login_id=login_id, owner_telegram_id=owner_telegram_id, method=LinkMethod.QR
    )
    _PENDING[login_id] = sess
    sess._task = asyncio.create_task(_qr_worker(sess))
    return sess


async def _qr_worker(sess: LoginSession) -> None:
    errors = importlib.import_module("pyrogram.errors")
    try:
        importlib.import_module("qrcode")
    except ImportError:
        sess.status = LoginStatus.ERROR
        sess.error = "qrcode paketi o'rnatilmagan"
        return

    client = _make_client(f"la_qr_{sess.login_id[:8]}")
    sess._client = client
    qr_mod = importlib.import_module("pyrogram.qrlogin")
    qr_login_cls = qr_mod.QRLogin

    try:
        await client.connect()
        qr_login = qr_login_cls(client, [])
        sess._qr_login = qr_login
        await qr_login.recreate()
        sess.qr_url = qr_login.url

        while time.time() - sess.created_at < _TTL_SEC:
            try:
                signed_in = await qr_login.wait(timeout=min(30, _TTL_SEC))
                if signed_in:
                    session_string: str = await client.export_session_string()
                    sess.result = {
                        **_user_payload(signed_in, None),
                        "session_string": session_string,
                    }
                    sess.status = LoginStatus.DONE
                    return
            except TimeoutError:
                await qr_login.recreate()
                sess.qr_url = qr_login.url
            except errors.AuthTokenExpired:
                await qr_login.recreate()
                sess.qr_url = qr_login.url
            except errors.SessionPasswordNeeded:
                sess.status = LoginStatus.NEED_PASSWORD
                with contextlib.suppress(Exception):
                    sess.password_hint = await client.get_password_hint()
                return
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        sess.status = LoginStatus.ERROR
        sess.error = str(exc)
    finally:
        if sess.status != LoginStatus.NEED_PASSWORD:
            await _disconnect_client(sess)


async def submit_qr_password(login_id: str, password: str) -> LoginSession:
    sess = get_login(login_id)
    if sess is None or sess.method != LinkMethod.QR:
        raise KeyError("login topilmadi")
    if sess.status != LoginStatus.NEED_PASSWORD:
        raise RuntimeError("2FA kutilmayapti")

    client = sess._client
    if client is None or not client.is_connected:
        sess.status = LoginStatus.ERROR
        sess.error = "Ulanish uzildi — QR ni qayta boshlang"
        return sess

    try:
        me = await client.check_password(password)
        session_string: str = await client.export_session_string()
        sess.result = {**_user_payload(me, None), "session_string": session_string}
        sess.status = LoginStatus.DONE
    except Exception as exc:
        sess.status = LoginStatus.ERROR
        sess.error = str(exc)
    finally:
        await _disconnect_client(sess)
    return sess


async def start_phone_login(owner_telegram_id: int, phone: str) -> LoginSession:
    _purge_expired()
    login_id = secrets.token_urlsafe(16)
    phone_norm = normalize_phone(phone)
    sess = LoginSession(
        login_id=login_id,
        owner_telegram_id=owner_telegram_id,
        method=LinkMethod.PHONE,
        phone=phone_norm,
    )
    _PENDING[login_id] = sess

    client = _make_client(f"la_ph_{login_id[:8]}")
    sess._client = client
    await client.connect()
    sent = await client.send_code(phone_norm)
    sess.phone_code_hash = sent.phone_code_hash
    return sess


async def complete_phone_login(
    login_id: str,
    *,
    code: str,
    password: str | None = None,
) -> LoginSession:
    sess = get_login(login_id)
    if sess is None or sess.method != LinkMethod.PHONE:
        raise KeyError("login topilmadi")
    if not sess.phone or not sess.phone_code_hash:
        raise RuntimeError("telefon login boshlanmagan")

    client = sess._client
    if client is None:
        sess.status = LoginStatus.ERROR
        sess.error = "Ulanish yo'q"
        return sess

    errors = importlib.import_module("pyrogram.errors")
    try:
        await client.sign_in(sess.phone, sess.phone_code_hash, code.strip())
    except errors.SessionPasswordNeeded:
        if not password:
            sess.status = LoginStatus.NEED_PASSWORD
            with contextlib.suppress(Exception):
                sess.password_hint = await client.get_password_hint()
            return sess
        await client.check_password(password)

    me = await client.get_me()
    session_string: str = await client.export_session_string()
    sess.result = {**_user_payload(me, sess.phone), "session_string": session_string}
    sess.status = LoginStatus.DONE
    await _disconnect_client(sess)
    return sess
