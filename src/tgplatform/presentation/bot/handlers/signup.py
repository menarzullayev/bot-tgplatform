"""Workspace signup (B2B, approval-gated) — prospekt so'rovi + egasi tasdiqi.

Oqim: intent=owner → :func:`begin_signup` biznes nomini so'raydi →
:func:`signup_name` so'rovni yozadi (PENDING) + egalarni ogohlantiradi →
egasi :func:`signup_approve` bossa yangi Tenant ochiladi (owner roli bilan).
"""

from __future__ import annotations

import logging
import re

import sqlalchemy as sa
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.signup.application.auto import (
    ApprovalOutcome,
    process_signup_request,
)
from tgplatform.presentation.bot.keyboards.industry import INDUSTRY_PREFIX, build_industry_kb
from tgplatform.presentation.bot.keyboards.intent import (
    SIGNUP_APPLY,
    SIGNUP_APPROVE_PREFIX,
    SIGNUP_REJECT_PREFIX,
    build_signup_review_kb,
)
from tgplatform.presentation.bot.routing import resolve_lang
from tgplatform.presentation.bot.states.signup import Signup
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import DEFAULT_LANG, get_user_lang, t
from tgplatform.shared.models.refs import (
    DEFAULT_REF_SOURCE,
    REF_PREFIX,
    create_ref,
    set_active_tenant,
)
from tgplatform.shared.models.signup import SignupRequestRepo, SignupStatus
from tgplatform.shared.templates import IndustryCode, get_template
from tgplatform.shared.tenancy import AuditLog, TenantContext, TenantRepo, UserRole
from tgplatform.shared.tenancy.models import TenantUser

__all__ = ["begin_signup", "router"]

_log = logging.getLogger(__name__)
router = Router(name="signup")


async def begin_signup(message: Message, state: FSMContext, lang: str) -> None:
    """Biznes nomi so'raladi va FSM Signup.business_name holatiga o'tadi."""
    await state.set_state(Signup.business_name)
    await message.answer(t("signup.ask_name", lang))


def _slugify(name: str, req_id: int) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]
    return f"{base or 'ws'}-{req_id}"


def _parse_id(data: str | None, prefix: str) -> int | None:
    raw = (data or "").removeprefix(prefix)
    return int(raw) if raw.isdigit() else None


async def _owner_ids(session: AsyncSession, tenant_id: int) -> list[int]:
    stmt = sa.select(TenantUser.telegram_id).where(
        TenantUser.tenant_id == tenant_id,
        TenantUser.role.in_([UserRole.OWNER, UserRole.ADMIN]),
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [int(r) for r in rows]


@router.callback_query(F.data == SIGNUP_APPLY)
async def signup_apply(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    """Qayta so'rov: niyatni owner qilib biznes nomini qayta so'raydi."""
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    async with session_scope() as session:
        lang = await resolve_lang(
            session, tenant.tenant_id, callback.from_user.id, callback.from_user.language_code
        )
    await callback.answer()
    await begin_signup(callback.message, state, lang)


@router.message(Signup.business_name, F.text & ~F.text.startswith("/"))
async def signup_name(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    """Biznes nomi keldi → industry tanlash qadamiga o'tamiz (so'rovni hali yozmaymiz)."""
    if message.from_user is None:
        return
    business = (message.text or "").strip()[:128] or "—"
    uid = message.from_user.id
    async with session_scope() as session:
        applicant_lang = await resolve_lang(
            session, tenant.tenant_id, uid, message.from_user.language_code
        )
    # Industry tanlash uchun nomni FSM data'da saqlab turamiz.
    await state.update_data(business_name=business)
    await state.set_state(Signup.industry)
    await message.answer(
        t("signup.ask_industry", applicant_lang),
        reply_markup=build_industry_kb(applicant_lang),
    )


@router.callback_query(Signup.industry, F.data.startswith(INDUSTRY_PREFIX))
async def signup_industry(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    """Tarmoq tanlandi → SignupRequest yoziladi va darhol auto-evaluate qilinadi.

    Asosan ``signup_mode=auto`` da: filterlar o'tsa → yangi Tenant darhol ochiladi
    + welcome xabar + ref havola. Filterlar rad qilsa → aniq sabab xabari.
    ``signup_mode=manual`` bo'lsa eski admin alert oqimi qaytadi.
    """
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    industry_code = (callback.data or "").removeprefix(INDUSTRY_PREFIX)[:32]
    data = await state.get_data()
    business = str(data.get("business_name") or "—")
    uid = callback.from_user.id
    uname = callback.from_user.username
    fname = callback.from_user.first_name or ""

    new_tenant_name: str | None = None
    ref_token: str | None = None
    outcome: ApprovalOutcome | None = None

    async with session_scope() as session:
        repo = SignupRequestRepo(session, tenant_id=tenant.tenant_id)
        req = await repo.add(
            applicant_telegram_id=uid,
            applicant_username=uname,
            applicant_name=fname,
            business_name=business,
            industry=industry_code,
            status=SignupStatus.PENDING,
        )
        req_id = req.id
        applicant_lang = await resolve_lang(
            session, tenant.tenant_id, uid, callback.from_user.language_code
        )
        result = await process_signup_request(session, platform_tenant_id=tenant.tenant_id, req=req)
        outcome = result.outcome
        new_tenant_name = result.new_tenant_name
        ref_token = result.default_ref_token
        # Manual mode bo'lsa adminlarni notify qilamiz (eski oqim).
        manual_owners: list[int] = []
        manual_owner_langs: dict[int, str] = {}
        if outcome == ApprovalOutcome.DEFERRED_MANUAL:
            manual_owners = await _owner_ids(session, tenant.tenant_id)
            manual_owner_langs = {
                oid: (await get_user_lang(session, tenant.tenant_id, oid)) or DEFAULT_LANG
                for oid in manual_owners
            }

    await state.clear()
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)

    # ─── natija bo'yicha javob ───
    if outcome == ApprovalOutcome.APPROVED:
        username_bot = "bot"
        if callback.bot is not None:
            me = await callback.bot.get_me()
            username_bot = me.username or "bot"
        ref_url = f"https://t.me/{username_bot}?start={REF_PREFIX}{ref_token}"
        body = "\n".join(
            [
                t(
                    "signup.auto.approved",
                    applicant_lang,
                    tenant=new_tenant_name or business,
                ),
                "",
                t("signup.approved_default_ref", applicant_lang),
                ref_url,
                "",
                t("signup.auto.next_step", applicant_lang),
            ]
        )
        await callback.message.answer(body, disable_web_page_preview=True)
        return

    if outcome == ApprovalOutcome.DEFERRED_MANUAL:
        # Eski admin alert oqimi (signup_mode=manual)
        await callback.message.answer(t("signup.submitted", applicant_lang))
        if callback.bot is None:
            return
        for oid in manual_owners:
            olang = manual_owner_langs[oid]
            industry_label = t(f"industry.{industry_code}", olang)
            text = (
                t(
                    "signup.alert_owner",
                    olang,
                    name=fname,
                    username=uname or "—",
                    uid=uid,
                    business=business,
                )
                + f"\n🏷 {t('signup.industry_label', olang)}: {industry_label}"
            )
            try:
                await callback.bot.send_message(
                    oid, text, reply_markup=build_signup_review_kb(req_id, olang)
                )
            except Exception:
                _log.warning("signup eslatmasi yuborilmadi: %s", oid, exc_info=True)
        return

    # Auto-rad qilingan — aniq sabab (too_many | reserved_name | rate_limited | closed)
    key = f"signup.auto.{outcome.value}"
    await callback.message.answer(t(key, applicant_lang, business=business))


@router.callback_query(F.data.startswith(SIGNUP_APPROVE_PREFIX))
async def signup_approve(callback: CallbackQuery, tenant: TenantContext) -> None:
    """Egasi tasdiqlaydi → yangi Tenant + default ref + arizachi uchun active_tenant."""
    if callback.from_user is None or callback.bot is None:
        await callback.answer()
        return
    req_id = _parse_id(callback.data, SIGNUP_APPROVE_PREFIX)
    ref_token: str | None = None
    async with session_scope() as session:
        olang = (
            await get_user_lang(session, tenant.tenant_id, callback.from_user.id)
        ) or DEFAULT_LANG
        repo = SignupRequestRepo(session, tenant_id=tenant.tenant_id)
        req = await repo.get(req_id) if req_id is not None else None
        if req is None or req.status != SignupStatus.PENDING:
            await callback.answer(t("signup.gone", olang), show_alert=True)
            return
        new_tenant = await TenantRepo(session).create_tenant(
            slug=_slugify(req.business_name, req.id),
            name=req.business_name,
            owner_telegram_id=req.applicant_telegram_id,
            owner_username=req.applicant_username,
        )
        req.status = SignupStatus.APPROVED
        req.created_tenant_id = new_tenant.id
        # Template asosida tenant.settings'ni avtomatik to'ldiramiz (wizard owner
        # keyin "tasdiqlash/o'zgartirish" qila oladi).
        industry_code: str = req.industry or IndustryCode.OTHER.value
        tmpl = get_template(industry_code)
        new_tenant.settings = {
            **new_tenant.settings,
            "industry": industry_code,
            "modules": list(tmpl.modules),
            "preset_source": "industry_template",
        }
        applicant_id = req.applicant_telegram_id
        business = req.business_name
        applicant_lang = (
            await get_user_lang(session, tenant.tenant_id, applicant_id)
        ) or DEFAULT_LANG
        # Avto-default ref: yangi tenant darhol mijozlar uchun havola berib turishi mumkin.
        default_ref = await create_ref(
            session,
            tenant_id=new_tenant.id,
            created_by=applicant_id,
            source=DEFAULT_REF_SOURCE,
        )
        ref_token = default_ref.token
        # Arizachi keyingi /start'da yangi tenant kontekstida tursin.
        await set_active_tenant(session, telegram_id=applicant_id, tenant_id=new_tenant.id)
        session.add(
            AuditLog(
                tenant_id=tenant.tenant_id,
                actor_id=callback.from_user.id,
                action="signup.approve",
                payload={
                    "request_id": req.id,
                    "new_tenant_id": new_tenant.id,
                    "default_ref_token": ref_token,
                },
            )
        )
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t("signup.approved_owner", olang, business=business))
    # Arizachiga ref havolasi bilan xabar (Bug Vector username'idan link tuziladi).
    me = await callback.bot.get_me()
    bot_username = me.username or "bot"
    ref_url = f"https://t.me/{bot_username}?start={REF_PREFIX}{ref_token}"
    body = "\n".join(
        [
            t("signup.approved_applicant", applicant_lang),
            "",
            t("signup.approved_default_ref", applicant_lang),
            ref_url,
        ]
    )
    try:
        await callback.bot.send_message(applicant_id, body, disable_web_page_preview=True)
    except Exception:
        _log.warning("approve applicant xabari yuborilmadi", exc_info=True)


@router.callback_query(F.data.startswith(SIGNUP_REJECT_PREFIX))
async def signup_reject(callback: CallbackQuery, tenant: TenantContext) -> None:
    """Egasi rad etadi → so'rov REJECTED, prospektga xabar."""
    if callback.from_user is None or callback.bot is None:
        await callback.answer()
        return
    req_id = _parse_id(callback.data, SIGNUP_REJECT_PREFIX)
    async with session_scope() as session:
        olang = (
            await get_user_lang(session, tenant.tenant_id, callback.from_user.id)
        ) or DEFAULT_LANG
        repo = SignupRequestRepo(session, tenant_id=tenant.tenant_id)
        req = await repo.get(req_id) if req_id is not None else None
        if req is None or req.status != SignupStatus.PENDING:
            await callback.answer(t("signup.gone", olang), show_alert=True)
            return
        req.status = SignupStatus.REJECTED
        applicant_id = req.applicant_telegram_id
        business = req.business_name
        applicant_lang = (
            await get_user_lang(session, tenant.tenant_id, applicant_id)
        ) or DEFAULT_LANG
        session.add(
            AuditLog(
                tenant_id=tenant.tenant_id,
                actor_id=callback.from_user.id,
                action="signup.reject",
                payload={"request_id": req.id},
            )
        )
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t("signup.rejected_owner", olang, business=business))
    try:
        await callback.bot.send_message(
            applicant_id, t("signup.rejected_applicant", applicant_lang)
        )
    except Exception:
        _log.warning("reject applicant xabari yuborilmadi", exc_info=True)
