"""Linked accounts API — platform-scope (tenant'siz)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tgplatform.modules.linked_accounts.application.audit import log_root_action
from tgplatform.modules.linked_accounts.application.login_flow import (
    LoginStatus,
    complete_phone_login,
    get_login,
    start_phone_login,
    start_qr_login,
    submit_qr_password,
)
from tgplatform.modules.linked_accounts.domain.root import is_root_admin
from tgplatform.modules.linked_accounts.infrastructure.repo import UserLinkedAccountRepo
from tgplatform.modules.linked_accounts.infrastructure.sync import remove_account_from_disk
from tgplatform.presentation.api.deps import PlatformUserDep, SessionDep
from tgplatform.shared.config import get_settings

router = APIRouter(prefix="/accounts", tags=["linked-accounts"])


class AccountOut(BaseModel):
    id: int
    owner_telegram_id: int | None = None
    linked_telegram_id: int
    phone_masked: str | None
    username: str | None
    first_name: str | None
    label: str | None
    media_chat_id: int | None
    media_chat_username: str | None
    is_premium: bool
    is_active: bool
    link_method: str


class AccountListOut(BaseModel):
    items: list[AccountOut]
    count: int


class OwnerSummaryOut(BaseModel):
    owner_telegram_id: int
    account_count: int


class AccountPatchIn(BaseModel):
    label: str | None = None
    media_chat_id: int | None = None
    media_chat_username: str | None = Field(default=None, max_length=64)
    is_active: bool | None = None


class LoginStartOut(BaseModel):
    login_id: str
    status: str
    qr_url: str | None = None
    phone: str | None = None


class LoginStatusOut(BaseModel):
    login_id: str
    status: str
    qr_url: str | None = None
    password_hint: str | None = None
    error: str | None = None
    account_id: int | None = None


class PhoneSendIn(BaseModel):
    phone: str = Field(min_length=8, max_length=20)


class PhoneSignIn(BaseModel):
    login_id: str
    code: str = Field(min_length=4, max_length=10)
    password: str | None = None


class PasswordIn(BaseModel):
    password: str = Field(min_length=1)


class SessionOut(BaseModel):
    account_id: int
    session_string: str


def _to_out(row: Any, *, include_owner: bool = False) -> AccountOut:
    return AccountOut(
        id=row.id,
        owner_telegram_id=int(row.owner_telegram_id) if include_owner else None,
        linked_telegram_id=row.linked_telegram_id,
        phone_masked=row.phone_masked,
        username=row.username,
        first_name=row.first_name,
        label=row.label,
        media_chat_id=row.media_chat_id,
        media_chat_username=row.media_chat_username,
        is_premium=row.is_premium,
        is_active=row.is_active,
        link_method=row.link_method.value
        if hasattr(row.link_method, "value")
        else str(row.link_method),
    )


async def _persist_login_result(
    session: Any,
    owner_id: int,
    login_sess: Any,
) -> int | None:
    if login_sess.saved_account_id is not None:
        saved_id: int | None = login_sess.saved_account_id
        return saved_id
    if not login_sess.result:
        return None
    repo = UserLinkedAccountRepo(session)
    row = await repo.add_account(
        owner_telegram_id=owner_id,
        linked_telegram_id=int(login_sess.result["linked_telegram_id"]),
        session_string=str(login_sess.result["session_string"]),
        phone=login_sess.result.get("phone"),
        username=login_sess.result.get("username"),
        first_name=login_sess.result.get("first_name"),
        link_method=login_sess.method,
        is_premium=bool(login_sess.result.get("is_premium")),
    )
    login_sess.saved_account_id = int(row.id)
    saved_acc: int | None = login_sess.saved_account_id
    return saved_acc


@router.get("", response_model=AccountListOut)
async def list_accounts(user: PlatformUserDep, session: SessionDep) -> AccountListOut:
    repo = UserLinkedAccountRepo(session)
    rows = await repo.list_by_owner(user.telegram_id)
    return AccountListOut(items=[_to_out(r) for r in rows], count=len(rows))


# ─── ROOT admin (literal pathlar /{account_id} dan oldin) ───


@router.get("/admin/all", response_model=AccountListOut)
async def admin_list_all_accounts(
    user: PlatformUserDep,
    session: SessionDep,
    owner_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> AccountListOut:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    rows = await repo.list_all(owner_telegram_id=owner_id, limit=limit, offset=offset)
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="accounts.list_all",
        payload={"owner_id": owner_id, "count": len(rows)},
    )
    return AccountListOut(
        items=[_to_out(r, include_owner=True) for r in rows],
        count=len(rows),
    )


@router.get("/admin/owners", response_model=list[OwnerSummaryOut])
async def admin_list_owners(user: PlatformUserDep, session: SessionDep) -> list[OwnerSummaryOut]:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    rows = await repo.list_owner_summaries()
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="accounts.list_owners",
        payload={"count": len(rows)},
    )
    return [
        OwnerSummaryOut(owner_telegram_id=r.owner_telegram_id, account_count=r.account_count)
        for r in rows
    ]


@router.get("/admin/{account_id}", response_model=AccountOut)
async def admin_get_account(
    account_id: int, user: PlatformUserDep, session: SessionDep
) -> AccountOut:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    row = await repo.get(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Account topilmadi")
    return _to_out(row, include_owner=True)


@router.patch("/admin/{account_id}", response_model=AccountOut)
async def admin_patch_account(
    account_id: int,
    body: AccountPatchIn,
    user: PlatformUserDep,
    session: SessionDep,
) -> AccountOut:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    row = await repo.get(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Account topilmadi")
    if body.label is not None:
        row.label = body.label.strip() or None
    if body.media_chat_id is not None:
        row.media_chat_id = body.media_chat_id
    if body.media_chat_username is not None:
        row.media_chat_username = body.media_chat_username.strip().lstrip("@") or None
    if body.is_active is not None:
        row.is_active = body.is_active
    await session.flush()
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="accounts.patch",
        payload={"account_id": account_id, "owner_id": row.owner_telegram_id},
    )
    return _to_out(row, include_owner=True)


@router.delete("/admin/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_account(account_id: int, user: PlatformUserDep, session: SessionDep) -> None:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    row = await repo.get(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Account topilmadi")
    owner_id = int(row.owner_telegram_id)
    linked_id = int(row.linked_telegram_id)
    await repo.delete_account_row(row)
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="accounts.delete",
        payload={"account_id": account_id, "owner_id": owner_id, "linked_id": linked_id},
    )


@router.get("/{account_id}", response_model=AccountOut)
async def get_account(account_id: int, user: PlatformUserDep, session: SessionDep) -> AccountOut:
    repo = UserLinkedAccountRepo(session)
    row = await repo.get_owned(account_id, user.telegram_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account topilmadi")
    return _to_out(row)


@router.patch("/{account_id}", response_model=AccountOut)
async def patch_account(
    account_id: int,
    body: AccountPatchIn,
    user: PlatformUserDep,
    session: SessionDep,
) -> AccountOut:
    repo = UserLinkedAccountRepo(session)
    row = await repo.get_owned(account_id, user.telegram_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account topilmadi")
    if body.label is not None:
        row.label = body.label.strip() or None
    if body.media_chat_id is not None:
        row.media_chat_id = body.media_chat_id
    if body.media_chat_username is not None:
        uname = body.media_chat_username.strip().lstrip("@") or None
        row.media_chat_username = uname
    if body.is_active is not None:
        row.is_active = body.is_active
    await session.flush()
    return _to_out(row)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(account_id: int, user: PlatformUserDep, session: SessionDep) -> None:
    repo = UserLinkedAccountRepo(session)
    row = await repo.get_owned(account_id, user.telegram_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account topilmadi")
    remove_account_from_disk(int(row.owner_telegram_id), int(row.linked_telegram_id))
    await session.delete(row)


@router.post("/login/qr/start", response_model=LoginStartOut)
async def qr_login_start(user: PlatformUserDep, session: SessionDep) -> LoginStartOut:
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        raise HTTPException(status_code=500, detail="API_ID/API_HASH sozlanmagan")
    sess = await start_qr_login(user.telegram_id)
    return LoginStartOut(
        login_id=sess.login_id,
        status=sess.status.value,
        qr_url=sess.qr_url,
    )


@router.get("/login/{login_id}", response_model=LoginStatusOut)
async def login_status(login_id: str, user: PlatformUserDep, session: SessionDep) -> LoginStatusOut:
    sess = get_login(login_id)
    if sess is None or sess.owner_telegram_id != user.telegram_id:
        raise HTTPException(status_code=404, detail="Login topilmadi")

    account_id: int | None = None
    if sess.status == LoginStatus.DONE and sess.result:
        account_id = await _persist_login_result(session, user.telegram_id, sess)

    return LoginStatusOut(
        login_id=login_id,
        status=sess.status.value,
        qr_url=sess.qr_url,
        password_hint=sess.password_hint,
        error=sess.error,
        account_id=account_id,
    )


@router.post("/login/qr/{login_id}/password", response_model=LoginStatusOut)
async def qr_login_password(
    login_id: str,
    body: PasswordIn,
    user: PlatformUserDep,
    session: SessionDep,
) -> LoginStatusOut:
    sess = get_login(login_id)
    if sess is None or sess.owner_telegram_id != user.telegram_id:
        raise HTTPException(status_code=404, detail="Login topilmadi")
    sess = await submit_qr_password(login_id, body.password)
    account_id: int | None = None
    if sess.status == LoginStatus.DONE and sess.result:
        account_id = await _persist_login_result(session, user.telegram_id, sess)
    return LoginStatusOut(
        login_id=login_id,
        status=sess.status.value,
        error=sess.error,
        account_id=account_id,
    )


@router.post("/login/phone/send-code", response_model=LoginStartOut)
async def phone_send_code(
    body: PhoneSendIn, user: PlatformUserDep, session: SessionDep
) -> LoginStartOut:
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        raise HTTPException(status_code=500, detail="API_ID/API_HASH sozlanmagan")
    try:
        sess = await start_phone_login(user.telegram_id, body.phone)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return LoginStartOut(
        login_id=sess.login_id,
        status=sess.status.value,
        phone=sess.phone,
    )


@router.post("/login/phone/sign-in", response_model=LoginStatusOut)
async def phone_sign_in(
    body: PhoneSignIn, user: PlatformUserDep, session: SessionDep
) -> LoginStatusOut:
    sess = get_login(body.login_id)
    if sess is None or sess.owner_telegram_id != user.telegram_id:
        raise HTTPException(status_code=404, detail="Login topilmadi")
    try:
        sess = await complete_phone_login(body.login_id, code=body.code, password=body.password)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    account_id: int | None = None
    if sess.status == LoginStatus.DONE and sess.result:
        account_id = await _persist_login_result(session, user.telegram_id, sess)
    return LoginStatusOut(
        login_id=body.login_id,
        status=sess.status.value,
        password_hint=sess.password_hint,
        error=sess.error,
        account_id=account_id,
    )


@router.get("/admin/{account_id}/session", response_model=SessionOut)
async def admin_export_session(
    account_id: int, user: PlatformUserDep, session: SessionDep
) -> SessionOut:
    if not is_root_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Faqat ROOT admin")
    repo = UserLinkedAccountRepo(session)
    row = await repo.get(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Account topilmadi")
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="accounts.export_session",
        payload={
            "account_id": account_id,
            "owner_id": row.owner_telegram_id,
            "linked_id": row.linked_telegram_id,
        },
    )
    return SessionOut(
        account_id=account_id,
        session_string=UserLinkedAccountRepo.reveal_session(row),
    )
