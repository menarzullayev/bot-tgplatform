"""AI Chatbot sozlamalari — inline toggle panel + hujjat yuklash (FSM).

Entry: ``/ai`` (yoki ``aicfg:home`` callback) — joriy AI sozlamalarini ko'rsatadi
va inline tugmalar orqali o'zgartirishga imkon beradi:

  * **Rejim** — ``grounded`` (faqat faktlar doirasida) ⇄ ``persona`` (erkin uslub);
  * **Model-tier** — ``haiku`` (tez/arzon) ⇄ ``sonnet`` (kuchli);
  * **Guardrails** — taqiqlangan mavzular (kalit-so'zlar) ro'yxati. Default
    himoya toifalari (:mod:`tgplatform.modules.ai.domain.guardrails` dan) ham ko'rsatiladi;
    foydalanuvchi qo'shimcha mavzu qo'sha oladi yoki ro'yxatni tozalaydi;
  * **Hujjat yuklash** — foydalanuvchi botga fayl yuborsa, u bilim bazasiga
    (:class:`~tgplatform.shared.models.knowledge.KbDocumentRepo`) ``source_type=doc``,
    ``status=pending`` bilan yoziladi (indekslash keyingi bosqichda).

Saqlash: AI sozlamalari tenant-darajadagi :attr:`Tenant.settings` JSON ichida
``settings["ai"] = {"mode", "tier", "banned_topics"}`` ko'rinishida turadi.
``Tenant`` platforma-darajadagi (scoped EMAS) jadval, shu bois u
:class:`~tgplatform.shared.tenancy.TenantRepo` orqali o'qiladi/yoziladi.
``sa.JSON`` ustuni in-place o'zgarishni kuzatmaydi — shu sababli har yozuvda
``tenant_row.settings`` BUTUNLAY qayta tayinlanadi (dirty-flag uchun).

Taqiqlangan mavzular guardrail tekshiruviga ``guardrails.check(text,
banned_topics=...)`` orqali ulanadi (business handler'da chaqiriladi).

Import paytida tarmoq/DB/AI chaqiruvi YO'Q — faqat ``Router`` va sof
klaviatura-quruvchilar; barcha I/O handler ichida, ``session_scope()`` doirasida.
"""

from __future__ import annotations

from typing import Any, Final

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    Document,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from tgplatform.modules.ai.domain import guardrails
from tgplatform.presentation.bot.states.ai_config import AiConfigStates
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.knowledge import (
    KbDocumentRepo,
    KbDocumentStatus,
    KbSourceType,
)
from tgplatform.shared.tenancy import Tenant, TenantContext, TenantRepo

__all__ = ["router"]

router = Router(name="ai_config")

# ─── Callback sxema ─────────────────────────────────────────────────────────
_CB_PREFIX: Final[str] = "aicfg:"
_CB_HOME: Final[str] = f"{_CB_PREFIX}home"
_CB_MODE: Final[str] = f"{_CB_PREFIX}mode"
_CB_TIER: Final[str] = f"{_CB_PREFIX}tier"
_CB_ADD_TOPIC: Final[str] = f"{_CB_PREFIX}add_topic"
_CB_CLEAR_TOPICS: Final[str] = f"{_CB_PREFIX}clear_topics"
_CB_UPLOAD: Final[str] = f"{_CB_PREFIX}upload"
_CB_CANCEL: Final[str] = f"{_CB_PREFIX}cancel"

# ─── Sozlama kalitlari va qiymatlari ─────────────────────────────────────────
_SETTINGS_KEY: Final[str] = "ai"
_K_MODE: Final[str] = "mode"
_K_TIER: Final[str] = "tier"
_K_TOPICS: Final[str] = "banned_topics"

_MODE_GROUNDED: Final[str] = "grounded"
_MODE_PERSONA: Final[str] = "persona"
_TIER_HAIKU: Final[str] = "haiku"
_TIER_SONNET: Final[str] = "sonnet"

_DEFAULT_MODE: Final[str] = _MODE_GROUNDED
_DEFAULT_TIER: Final[str] = _TIER_HAIKU

_MODE_LABELS: Final[dict[str, str]] = {
    _MODE_GROUNDED: "📚 Grounded (faqat faktlar)",
    _MODE_PERSONA: "🎭 Persona (erkin uslub)",
}
_TIER_LABELS: Final[dict[str, str]] = {
    _TIER_HAIKU: "⚡️ Haiku (tez/arzon)",
    _TIER_SONNET: "🧠 Sonnet (kuchli)",
}

# Guardrails default himoya toifalari (foydalanuvchiga ko'rsatish uchun) —
# guardrails modulidagi public frozenset'larga bog'langan. Har doim faol,
# o'chirilmaydi. Kalit-so'zlar soni guardrails moduldan dinamik olinadi, shu bois
# default ro'yxat o'zgarsa panel ham avtomatik yangilanadi.
_DEFAULT_GUARDRAIL_CATEGORIES: Final[tuple[tuple[str, frozenset[str]], ...]] = (
    ("💸 pul/moliya", guardrails.MONEY),
    ("🤝 va'da/majburiyat", guardrails.PROMISE),
    ("🔒 maxfiy/shaxsiy", guardrails.SECRET),
)

# Bitta hujjat sarlavhasi uchun maksimal uzunlik (KbDocument.title — String(255)).
_TITLE_MAX: Final[int] = 255
# Bitta taqiqlangan mavzu uchun maksimal uzunlik (mantiqiy chegara).
_TOPIC_MAX: Final[int] = 64
_TOPICS_MAX_COUNT: Final[int] = 50


# ─── Sozlama o'qish/yozish helperlari ────────────────────────────────────────


def _read_ai_settings(raw: dict[str, Any]) -> tuple[str, str, list[str]]:
    """``Tenant.settings`` dan AI bo'limini default'lar bilan o'qiydi.

    Yaroqsiz/yo'q qiymatlar default'ga tushadi — panel doim izchil ko'rinadi.
    """
    section = raw.get(_SETTINGS_KEY)
    if not isinstance(section, dict):
        return _DEFAULT_MODE, _DEFAULT_TIER, []

    mode = section.get(_K_MODE)
    if mode not in (_MODE_GROUNDED, _MODE_PERSONA):
        mode = _DEFAULT_MODE

    tier = section.get(_K_TIER)
    if tier not in (_TIER_HAIKU, _TIER_SONNET):
        tier = _DEFAULT_TIER

    raw_topics = section.get(_K_TOPICS)
    topics: list[str] = (
        [str(t) for t in raw_topics if isinstance(t, str) and t.strip()]
        if isinstance(raw_topics, list)
        else []
    )
    return mode, tier, topics


def _write_ai_settings(
    current: dict[str, Any], *, mode: str, tier: str, topics: list[str]
) -> dict[str, Any]:
    """AI bo'limi yangilangan YANGI ``settings`` dict qaytaradi (immutable uslub).

    Butun dict qayta quriladi — ``sa.JSON`` in-place mutatsiyani kuzatmagani
    uchun chaqiruvchi natijani ``tenant_row.settings`` ga to'liq tayinlaydi.
    """
    return {
        **current,
        _SETTINGS_KEY: {_K_MODE: mode, _K_TIER: tier, _K_TOPICS: topics},
    }


async def _load_tenant(session_tenant_id: int, repo: TenantRepo) -> Tenant | None:
    """Tenant qatorini platforma-darajadagi repo orqali oladi (scoped EMAS)."""
    return await repo.get(session_tenant_id)


# ─── Klaviatura / matn quruvchilar (sof funksiyalar) ─────────────────────────


def _build_panel_keyboard(*, mode: str, tier: str) -> InlineKeyboardMarkup:
    """AI sozlamalar paneli uchun inline klaviatura quradi (tarmoqsiz)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"Rejim: {_MODE_LABELS[mode]}", callback_data=_CB_MODE)],
            [InlineKeyboardButton(text=f"Model: {_TIER_LABELS[tier]}", callback_data=_CB_TIER)],
            [
                InlineKeyboardButton(text="🚫 Taqiq qo'shish", callback_data=_CB_ADD_TOPIC),
                InlineKeyboardButton(text="🧹 Tozalash", callback_data=_CB_CLEAR_TOPICS),
            ],
            [InlineKeyboardButton(text="📎 Hujjat yuklash", callback_data=_CB_UPLOAD)],
        ]
    )


def _build_cancel_keyboard() -> InlineKeyboardMarkup:
    """FSM kiritish jarayonida bekor qilish tugmasi."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✖️ Bekor qilish", callback_data=_CB_CANCEL)]]
    )


def _render_panel_text(*, mode: str, tier: str, topics: list[str]) -> str:
    """Joriy AI sozlamalarini o'qiladigan matnga aylantiradi."""
    defaults = "\n".join(
        f"  • {label} ({len(words)} kalit-so'z)" for label, words in _DEFAULT_GUARDRAIL_CATEGORIES
    )
    if topics:
        custom = "\n".join(f"  • {t}" for t in topics)
    else:
        custom = "  (yo'q — faqat default himoya ishlaydi)"
    return (
        "🤖 <b>AI Chatbot sozlamalari</b>\n\n"
        f"<b>Rejim:</b> {_MODE_LABELS[mode]}\n"
        f"<b>Model:</b> {_TIER_LABELS[tier]}\n\n"
        "<b>Doimiy himoya toifalari:</b>\n"
        f"{defaults}\n\n"
        "<b>Qo'shimcha taqiqlangan mavzular:</b>\n"
        f"{custom}\n\n"
        "Quyidagi tugmalar orqali o'zgartiring yoki bilim bazasiga hujjat yuklang."
    )


async def _show_panel(message: Message, tenant: TenantContext, *, edit: bool) -> None:
    """Panelni joriy sozlamalar bilan ko'rsatadi (yangi xabar yoki tahrirlash)."""
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant_row = await _load_tenant(tenant.tenant_id, repo)
        raw: dict[str, Any] = tenant_row.settings if tenant_row is not None else {}
        mode, tier, topics = _read_ai_settings(raw)

    text = _render_panel_text(mode=mode, tier=tier, topics=topics)
    keyboard = _build_panel_keyboard(mode=mode, tier=tier)
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


# ─── Entry: /ai ──────────────────────────────────────────────────────────────


@router.message(Command("ai"))
async def handle_ai(message: Message, tenant: TenantContext, state: FSMContext) -> None:
    """``/ai`` — AI sozlamalar panelini ochadi (har qanday FSM holatini tozalaydi)."""
    await state.clear()
    await _show_panel(message, tenant, edit=False)


# ─── Navigatsiya / toggle callback'lari ──────────────────────────────────────


@router.callback_query(F.data == _CB_HOME)
async def handle_home(callback: CallbackQuery, tenant: TenantContext, state: FSMContext) -> None:
    """Panelga qaytish (FSM tozalanadi)."""
    await state.clear()
    await callback.answer()
    if isinstance(callback.message, Message):
        await _show_panel(callback.message, tenant, edit=True)


@router.callback_query(F.data == _CB_CANCEL)
async def handle_cancel(callback: CallbackQuery, tenant: TenantContext, state: FSMContext) -> None:
    """Interaktiv kiritishni bekor qiladi va panelga qaytaradi."""
    await state.clear()
    await callback.answer("Bekor qilindi.")
    if isinstance(callback.message, Message):
        await _show_panel(callback.message, tenant, edit=True)


@router.callback_query(F.data == _CB_MODE)
async def handle_toggle_mode(callback: CallbackQuery, tenant: TenantContext) -> None:
    """Rejimni grounded ⇄ persona ga almashtiradi va saqlaydi."""
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant_row = await _load_tenant(tenant.tenant_id, repo)
        if tenant_row is None:
            await callback.answer("Tenant topilmadi.", show_alert=True)
            return
        mode, tier, topics = _read_ai_settings(tenant_row.settings)
        mode = _MODE_PERSONA if mode == _MODE_GROUNDED else _MODE_GROUNDED
        tenant_row.settings = _write_ai_settings(
            tenant_row.settings, mode=mode, tier=tier, topics=topics
        )

    await callback.answer(f"Rejim: {_MODE_LABELS[mode]}")
    if isinstance(callback.message, Message):
        await _show_panel(callback.message, tenant, edit=True)


@router.callback_query(F.data == _CB_TIER)
async def handle_toggle_tier(callback: CallbackQuery, tenant: TenantContext) -> None:
    """Model-tier'ni haiku ⇄ sonnet ga almashtiradi va saqlaydi."""
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant_row = await _load_tenant(tenant.tenant_id, repo)
        if tenant_row is None:
            await callback.answer("Tenant topilmadi.", show_alert=True)
            return
        mode, tier, topics = _read_ai_settings(tenant_row.settings)
        tier = _TIER_SONNET if tier == _TIER_HAIKU else _TIER_HAIKU
        tenant_row.settings = _write_ai_settings(
            tenant_row.settings, mode=mode, tier=tier, topics=topics
        )

    await callback.answer(f"Model: {_TIER_LABELS[tier]}")
    if isinstance(callback.message, Message):
        await _show_panel(callback.message, tenant, edit=True)


@router.callback_query(F.data == _CB_CLEAR_TOPICS)
async def handle_clear_topics(callback: CallbackQuery, tenant: TenantContext) -> None:
    """Qo'shimcha taqiqlangan mavzular ro'yxatini tozalaydi."""
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant_row = await _load_tenant(tenant.tenant_id, repo)
        if tenant_row is None:
            await callback.answer("Tenant topilmadi.", show_alert=True)
            return
        mode, tier, _ = _read_ai_settings(tenant_row.settings)
        tenant_row.settings = _write_ai_settings(
            tenant_row.settings, mode=mode, tier=tier, topics=[]
        )

    await callback.answer("Taqiqlangan mavzular tozalandi.")
    if isinstance(callback.message, Message):
        await _show_panel(callback.message, tenant, edit=True)


# ─── FSM: taqiqlangan mavzu qo'shish ─────────────────────────────────────────


@router.callback_query(F.data == _CB_ADD_TOPIC)
async def handle_add_topic_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Taqiqlangan mavzu (kalit-so'z) kiritishni boshlaydi."""
    await state.set_state(AiConfigStates.adding_topic)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            "✍️ Taqiqlanadigan mavzu yoki kalit-so'zni yuboring "
            "(masalan: <i>raqobatchi narxlari</i>).\n\n"
            "Bu so'z mijoz xabari yoki AI javobida uchrasa, suhbat avtomatik "
            "operatorga yo'naltiriladi.",
            reply_markup=_build_cancel_keyboard(),
        )


@router.message(AiConfigStates.adding_topic, F.text)
async def handle_add_topic_value(
    message: Message, tenant: TenantContext, state: FSMContext
) -> None:
    """Kiritilgan mavzuni ro'yxatga qo'shadi (takror/uzunlik tekshiruvi bilan)."""
    topic = (message.text or "").strip()
    if not topic:
        await message.answer("Bo'sh matn — qaytadan urinib ko'ring.")
        return
    if len(topic) > _TOPIC_MAX:
        topic = topic[:_TOPIC_MAX]

    await state.clear()
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant_row = await _load_tenant(tenant.tenant_id, repo)
        if tenant_row is None:
            await message.answer("Tenant topilmadi.")
            return
        mode, tier, topics = _read_ai_settings(tenant_row.settings)

        normalized = topic.lower()
        already = any(t.lower() == normalized for t in topics)
        if not already and len(topics) < _TOPICS_MAX_COUNT:
            topics = [*topics, topic]
        tenant_row.settings = _write_ai_settings(
            tenant_row.settings, mode=mode, tier=tier, topics=topics
        )

    if already:
        note = "Bu mavzu allaqachon ro'yxatda."
    else:
        note = f"✅ Qo'shildi: <b>{topic}</b>"
        # Default guardrail'lar bu mavzuni allaqachon qamrab olganmi — ogohlantirish.
        if guardrails.check(topic):
            note += "\n(eslatma: bu so'z default himoya bilan ham qoplangan.)"
    await message.answer(note)
    await _show_panel(message, tenant, edit=False)


# ─── FSM: bilim bazasiga hujjat yuklash ──────────────────────────────────────


@router.callback_query(F.data == _CB_UPLOAD)
async def handle_upload_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Hujjat yuklash jarayonini boshlaydi — foydalanuvchidan fayl so'raydi."""
    await state.set_state(AiConfigStates.uploading_doc)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            "📎 Bilim bazasiga qo'shish uchun <b>hujjat (fayl)</b> yuboring.\n\n"
            "Qabul qilingan fayl <code>pending</code> holatida saqlanadi va "
            "keyingi bosqichda indekslanadi (RAG).",
            reply_markup=_build_cancel_keyboard(),
        )


@router.message(AiConfigStates.uploading_doc, F.document)
async def handle_upload_document(
    message: Message, tenant: TenantContext, state: FSMContext
) -> None:
    """Yuborilgan hujjatni ``KbDocumentRepo`` ga ``doc/pending`` bilan yozadi."""
    document: Document | None = message.document
    if document is None:  # pragma: no cover — F.document buni kafolatlaydi
        return

    await state.clear()
    title = (document.file_name or "hujjat")[:_TITLE_MAX]
    async with session_scope() as session:
        repo = KbDocumentRepo(session, tenant_id=tenant.tenant_id)
        await repo.add(
            source_type=KbSourceType.DOC,
            title=title,
            source_ref=document.file_id,
            status=KbDocumentStatus.PENDING,
        )

    await message.answer(
        f"✅ Hujjat qabul qilindi: <b>{title}</b>\n"
        "Holat: <code>pending</code> — tez orada indekslanadi."
    )
    await _show_panel(message, tenant, edit=False)


@router.message(AiConfigStates.uploading_doc)
async def handle_upload_not_a_document(message: Message) -> None:
    """Yuklash jarayonida hujjatsiz xabar kelsa, eslatma beradi."""
    await message.answer(
        "Iltimos, <b>fayl (hujjat)</b> yuboring yoki ✖️ tugmasi bilan bekor qiling."
    )
