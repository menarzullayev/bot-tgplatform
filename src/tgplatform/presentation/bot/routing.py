"""Til tanlangandan keyingi rol- va niyat-aware routing.

Uch xil shaxs bitta botga `/start` bosadi:

* **Staff** (``tenant_users``'da rol bor) → boshqaruv: sozlash tugamagan bo'lsa
  progress checklist, aks holda home dashboard (jonli holat + menyu).
* **Prospekt** (roli yo'q, niyat=``owner``) → workspace signup holati (approval-gated).
* **Mijoz** (roli yo'q, niyat=``customer``) → AI-birinchi salom; keyingi matn AI'ga oqadi.
* **Niyat hali yo'q** (roli yo'q) → intent chooser (workspace ochish / mijozman).

Yuborish: :mod:`tgplatform.presentation.bot.start_delivery` (``sendRichMessage``).
"""

from __future__ import annotations

import html
from typing import Any, NamedTuple

import sqlalchemy as sa
from aiogram.fsm.state import State
from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.linked_accounts.infrastructure.stats import fetch_platform_stats
from tgplatform.modules.start.domain.types import StartViewKey
from tgplatform.presentation.bot.keyboards.intent import build_intent_kb
from tgplatform.presentation.bot.keyboards.marketplace import build_marketplace_kb
from tgplatform.presentation.bot.keyboards.menu import build_main_menu
from tgplatform.presentation.bot.states.customer import CustomerChat
from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG, get_user_lang, t
from tgplatform.shared.models.content import Channel
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.models.signup import SignupRequestRepo, SignupStatus
from tgplatform.shared.tenancy import TenantRepo, UserRole
from tgplatform.shared.tenancy.models import Tenant, TenantUser


class StartView(NamedTuple):
    """Til tanlangach ko'rsatiladigan ko'rinish — Rich template + dinamik klaviatura."""

    view_key: StartViewKey
    lang: str
    context: dict[str, Any]
    text: str
    kb: InlineKeyboardMarkup | None = None
    state: State | None = None
    button_hidden: frozenset[str] = frozenset()


async def get_user_role(session: AsyncSession, tenant_id: int, telegram_id: int) -> UserRole | None:
    stmt = sa.select(TenantUser.role).where(
        TenantUser.tenant_id == tenant_id, TenantUser.telegram_id == telegram_id
    )
    role: UserRole | None = (await session.execute(stmt)).scalar_one_or_none()
    return role


async def _count_channels(session: AsyncSession, tenant_id: int) -> int:
    stmt = (
        sa.select(sa.func.count())
        .select_from(Channel)
        .where(Channel.tenant_id == tenant_id, Channel.is_active.is_(True))
    )
    return int((await session.execute(stmt)).scalar_one() or 0)


async def _setup_complete(session: AsyncSession, tenant_id: int) -> bool:
    """Wizard 'done' deb belgilangan bo'lsa to'liq (skip qilingan qadamlar ham OK)."""
    tenant = await TenantRepo(session).get(tenant_id)
    if tenant is None:
        return False
    step = str(tenant.settings.get("onboarding_step") or "")
    return step == "done"


async def _get_intent(session: AsyncSession, tenant_id: int, telegram_id: int) -> str | None:
    repo = ContactRepo(session, tenant_id=tenant_id)
    return await repo.get_intent(telegram_id)


async def resolve_lang(
    session: AsyncSession, tenant_id: int, telegram_id: int, tg_code: str | None
) -> str:
    lang = await get_user_lang(session, tenant_id, telegram_id)
    if lang:
        return lang
    return tg_code if tg_code in CORE_LANGS else DEFAULT_LANG


def _wizard_progress(settings: dict[str, object], has_channel: bool) -> tuple[bool, ...]:
    """5 qadam holatini (✅/⬜) qaytaradi: industry, persona, greeting, channel, invite."""
    has_industry = bool(settings.get("industry"))
    has_persona = bool(settings.get("ai_persona_tone"))
    has_greeting = bool(settings.get("greeting"))
    has_invite = settings.get("onboarding_step") in ("done", "invite")
    return (has_industry, has_persona, has_greeting, has_channel, has_invite)


def _checklist_lines_html(progress: tuple[bool, ...], labels: list[str]) -> str:
    parts = [
        f"{'✅' if ok else '⬜'} {html.escape(label)}"
        for ok, label in zip(progress, labels, strict=False)
    ]
    return "<br/>".join(parts)


# ─── staff ko'rinishlari ───
async def _home_view(session: AsyncSession, tenant_id: int, lang: str, name: str) -> StartView:
    channels = await _count_channels(session, tenant_id)
    contacts = await ContactRepo(session, tenant_id=tenant_id).count_all()
    pending = await SignupRequestRepo(session, tenant_id=tenant_id).count_pending()
    tenant = await TenantRepo(session).get(tenant_id)
    settings = dict(tenant.settings) if tenant else {}
    progress = _wizard_progress(settings, channels > 0)
    done = sum(1 for ok in progress if ok)
    total = len(progress)

    onb_line = t("home.stat_onboarding", lang, done=done, total=total) if done < total else None
    onboarding_row = ""
    if done < total:
        onboarding_row = f"<tr><td>🚀 Onboarding</td><td>{done}/{total}</td></tr>"

    lines = [
        t("home.greet", lang, name=name),
        "",
        t("home.status_title", lang),
        t("home.stat_channels", lang, n=channels),
        t("home.stat_contacts", lang, n=contacts),
        t("home.stat_signups", lang, n=pending),
    ]
    if onb_line is not None:
        lines.append(onb_line)
    lines += ["", t("home.menu_hint", lang)]
    plain = "\n".join(lines)

    return StartView(
        view_key="staff_home",
        lang=lang,
        context={
            "name": html.escape(name),
            "channels": channels,
            "contacts": contacts,
            "pending": pending,
            "onboarding_row": onboarding_row,
        },
        text=plain,
        kb=build_main_menu(),
    )


async def _checklist_view(session: AsyncSession, tenant_id: int, lang: str) -> StartView:
    has_channel = await _count_channels(session, tenant_id) > 0
    tenant = await TenantRepo(session).get(tenant_id)
    settings = dict(tenant.settings) if tenant else {}
    progress = _wizard_progress(settings, has_channel)
    labels = [
        t("wizard.step.template", lang),
        t("wizard.step.persona", lang),
        t("wizard.step.greeting", lang),
        t("wizard.step.channel", lang),
        t("wizard.step.invite", lang),
    ]
    done = sum(1 for ok in progress if ok)
    total = len(progress)
    lines = [t("checklist.title", lang, done=done, total=total), ""]
    for ok, label in zip(progress, labels, strict=False):
        lines.append(f"{'✅' if ok else '⬜'} {label}")

    return StartView(
        view_key="staff_checklist",
        lang=lang,
        context={
            "done": done,
            "total": total,
            "checklist_lines": _checklist_lines_html(progress, labels),
        },
        text="\n".join(lines),
        kb=None,
    )


# ─── prospekt (signup) ko'rinishi ───
async def _signup_status_view(
    session: AsyncSession, tenant_id: int, telegram_id: int, lang: str
) -> StartView:
    repo = SignupRequestRepo(session, tenant_id=tenant_id)
    latest = await repo.latest_for(telegram_id)

    if latest is None:
        body = t("signup.submitted", lang)
        return StartView(
            view_key="signup",
            lang=lang,
            context={"signup_body": html.escape(body)},
            text=body,
            kb=None,
        )
    if latest.status == SignupStatus.PENDING:
        body = t("signup.pending", lang)
        return StartView(
            view_key="signup",
            lang=lang,
            context={"signup_body": html.escape(body)},
            text=body,
            kb=None,
            button_hidden=frozenset({"signup:apply"}),
        )
    if latest.status == SignupStatus.APPROVED:
        body = t("signup.approved_applicant", lang)
        return StartView(
            view_key="signup",
            lang=lang,
            context={"signup_body": html.escape(body)},
            text=body,
            kb=None,
            button_hidden=frozenset({"signup:apply"}),
        )
    body = t("signup.rejected_applicant", lang)
    return StartView(
        view_key="signup",
        lang=lang,
        context={"signup_body": html.escape(body)},
        text=body,
        kb=None,
    )


async def _list_discoverable_tenants(session: AsyncSession, exclude: int) -> list[Tenant]:
    stmt = (
        sa.select(Tenant)
        .where(Tenant.discoverable.is_(True), Tenant.id != exclude)
        .order_by(Tenant.name)
        .limit(20)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return list(rows)


async def _marketplace_view(
    session: AsyncSession, current_tenant_id: int, lang: str
) -> StartView | None:
    tenants = await _list_discoverable_tenants(session, exclude=current_tenant_id)
    if not tenants:
        return None
    title = t("marketplace.title", lang)
    return StartView(
        view_key="marketplace",
        lang=lang,
        context={},
        text=title,
        kb=build_marketplace_kb(tenants, lang),
    )


async def build_root_home_view(session: AsyncSession, lang: str, name: str) -> StartView:
    """ROOT panel — faqat ``/root`` yoki ``root:*`` callback orqali (``/start`` emas)."""
    stats = await fetch_platform_stats(session)
    plain = (
        f"🛡 ROOT Admin\n\nSalom, {name}!\n\n"
        f"Platform holati:\n"
        f"• Tenantlar: {stats.tenants}\n"
        f"• Tenant foydalanuvchilari: {stats.tenant_users}\n"
        f"• Ulangan accountlar: {stats.linked_accounts}\n"
        f"• Account egalari: {stats.linked_owners}\n"
        f"• Faol accountlar: {stats.active_accounts}\n"
    )
    return StartView(
        view_key="root_home",
        lang=lang,
        context={
            "name": html.escape(name),
            "tenants": stats.tenants,
            "tenant_users": stats.tenant_users,
            "linked_accounts": stats.linked_accounts,
            "linked_owners": stats.linked_owners,
            "active_accounts": stats.active_accounts,
        },
        text=plain,
        kb=None,
    )


async def resolve_start_view(
    session: AsyncSession, tenant_id: int, telegram_id: int, lang: str, name: str
) -> StartView:
    """Til tanlangach ko'rsatiladigan ko'rinish — rol va niyatga qarab.

    ROOT admin ham oddiy oqimdan o'tadi (staff/customer/intent). ROOT panel — ``/root``.
    """
    role = await get_user_role(session, tenant_id, telegram_id)
    if role is not None:
        if not await _setup_complete(session, tenant_id):
            return await _checklist_view(session, tenant_id, lang)
        return await _home_view(session, tenant_id, lang, name)

    intent = await _get_intent(session, tenant_id, telegram_id)
    if intent == "owner":
        return await _signup_status_view(session, tenant_id, telegram_id, lang)
    if intent == "customer":
        plain = t("customer.welcome", lang, name=name) + "\n\n" + t("customer.chat_hint", lang)
        return StartView(
            view_key="customer",
            lang=lang,
            context={"name": html.escape(name)},
            text=plain,
            kb=None,
            state=CustomerChat.waiting,
        )

    mkt = await _marketplace_view(session, tenant_id, lang)
    if mkt is not None:
        return mkt
    choose = t("intent.choose", lang)
    return StartView(
        view_key="intent",
        lang=lang,
        context={"name": html.escape(name)},
        text=choose,
        kb=build_intent_kb(lang),
    )
