"""``/post`` — RichText post composer FSM (HERO oqimi).

Foydalanuvchini bosqichma-bosqich post yaratishga olib boradi va natijani
:class:`~tgplatform.shared.models.content.Post` sifatida (``draft`` / ``scheduled``)
``content.PostRepo`` ga saqlaydi. Tanlangan kanallar ``PostTargetRepo`` ga, rejaa
``ScheduleRepo`` ga yoziladi.

Bosqichlar (:class:`~tgplatform.presentation.bot.states.post.PostFlow`):

    1. ``matn_kutilmoqda`` — foydalanuvchi matnni **Telegram'ning o'z formatlash**
       (``**qalin**``, ``__kursiv__``, ``||spoiler||``, ``code``, ``> iqtibos`` ...)
       bilan yuboradi. aiogram kiruvchi ``entities`` ni beradi; biz ularni
       ``message.html_text`` (HTML render) + xom ``entities`` JSON sifatida saqlaymiz.
    2. ``kanal_tanlash`` — ``ChannelRepo.active`` dan kelgan kanallar inline
       multi-select toggle bilan tanlanadi.
    3. ``jadval`` — "Hozir" (``DRAFT``, darrov chop etishga tayyor) yoki
       "Rejalashtirish" (``YYYY-MM-DD HH:MM`` UTC kiritiladi -> ``SCHEDULED`` + Schedule).
    4. ``tasdiqlash`` — PREVIEW: matn foydalanuvchiga AYNAN xabar (HTML) sifatida
       qayta yuboriladi -> Telegram render = preview. "Chop etish" tasdiqlaydi.

PREVIEW va saqlash bir xil ``(body_text, entities, parse_mode="HTML")`` juftligini
ishlatadi — shu bois ``content.py`` dagi ``/post <id>`` yuborish yo'li bilan to'liq
mos (``parse_mode=None if entities else parse_mode``).

Entry nuqtalari:
    * Command:  ``/post`` (``Command("post")``)
    * Callback: ``post:*`` (``_CB`` prefiksli — toggle/schedule/confirm/cancel)

Import paytida tarmoq/DB chaqiruvi YO'Q — faqat ``Router`` va sof funksiyalar.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    MessageEntity,
)

from tgplatform.presentation.bot.states.post import PostFlow
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.content import (
    Channel,
    ChannelRepo,
    PostRepo,
    PostStatus,
    PostTargetRepo,
    ScheduleRepo,
)
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

_log = logging.getLogger(__name__)
router = Router(name="post")

# ─── callback sxemasi ───
_CB = "post:"
_CB_TOGGLE = f"{_CB}ch:"  # post:ch:<channel_id>
_CB_CHANNELS_DONE = f"{_CB}ch_done"
_CB_SCHED_NOW = f"{_CB}now"
_CB_SCHED_LATER = f"{_CB}later"
_CB_CONFIRM = f"{_CB}confirm"
_CB_CANCEL = f"{_CB}cancel"

# ─── FSM data kalitlari ───
_K_TEXT = "body_text"
_K_ENTITIES = "entities"
_K_SELECTED = "selected"  # list[int] — tanlangan channel id'lar
_K_RUN_AT = "run_at"  # str | None — ISO UTC; None => DRAFT (hozir)

_PARSE_MODE = "HTML"
_SCHEDULE_TZ = "UTC"
_DT_FORMAT = "%Y-%m-%d %H:%M"

_FORMAT_HINT = (
    "✍️ Post matnini yuboring.\n\n"
    "Telegram formatlashidan foydalaning:\n"
    "• <b>qalin</b>, <i>kursiv</i>, <u>tagchiziq</u>, <s>chizilgan</s>\n"
    "• <code>kod</code>, <tg-spoiler>spoiler</tg-spoiler>\n"
    "• iqtibos (&gt; belgisi), havola, mention\n\n"
    "Matnni odatdagidek formatlab yuboring — men uni aynan shu ko'rinishda saqlayman."
)


# ─── sof yordamchilar ───
def _dump_entities(entities: Sequence[MessageEntity] | None) -> list[dict[str, Any]]:
    """aiogram ``entities`` ni DB uchun JSON-xavfsiz ``list[dict]`` ga aylantiradi.

    ``content.py`` dagi ``MessageEntity.model_validate`` bilan to'liq round-trip.
    """
    if not entities:
        return []
    return [e.model_dump(mode="json", exclude_none=True) for e in entities]


def _load_entities(raw: Sequence[Any]) -> list[MessageEntity] | None:
    """Saqlangan xom entity'larni preview uchun aiogram :class:`MessageEntity` ga."""
    items = [MessageEntity.model_validate(r) for r in raw if isinstance(r, dict)]
    return items or None


def _channels_keyboard(channels: Sequence[Channel], selected: set[int]) -> InlineKeyboardMarkup:
    """Multi-select kanal toggle klaviaturasi (✅ tanlangan, ▫️ tanlanmagan)."""
    rows: list[list[InlineKeyboardButton]] = []
    for ch in channels:
        mark = "✅" if ch.id in selected else "▫️"
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{mark} {ch.title}",
                    callback_data=f"{_CB_TOGGLE}{ch.id}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(text="➡️ Davom etish", callback_data=_CB_CHANNELS_DONE),
            InlineKeyboardButton(text="❌ Bekor", callback_data=_CB_CANCEL),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _schedule_keyboard() -> InlineKeyboardMarkup:
    """Jadval tanlash: hozir / rejalashtirish / bekor."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⚡️ Hozir", callback_data=_CB_SCHED_NOW),
                InlineKeyboardButton(text="🗓 Rejalashtirish", callback_data=_CB_SCHED_LATER),
            ],
            [InlineKeyboardButton(text="❌ Bekor", callback_data=_CB_CANCEL)],
        ]
    )


def _confirm_keyboard() -> InlineKeyboardMarkup:
    """Yakuniy tasdiqlash klaviaturasi."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚀 Chop etish", callback_data=_CB_CONFIRM),
                InlineKeyboardButton(text="❌ Bekor", callback_data=_CB_CANCEL),
            ]
        ]
    )


def _parse_run_at(raw: str) -> datetime | None:
    """``YYYY-MM-DD HH:MM`` (UTC) ni ``datetime`` ga; noto'g'ri bo'lsa ``None``."""
    try:
        naive = datetime.strptime(raw.strip(), _DT_FORMAT)  # noqa: DTZ007 - UTC by contract, tzinfo set below
    except ValueError:
        return None
    return naive.replace(tzinfo=UTC)


# ─── 1) entry: /post ───
@router.message(Command("post"))
async def handle_post_start(message: Message, state: FSMContext) -> None:
    """``/post`` — composer'ni boshlaydi, post matnini so'raydi."""
    await state.clear()
    await state.set_state(PostFlow.matn_kutilmoqda)
    await message.answer(_FORMAT_HINT)


# ─── 2) matnni qabul qilish -> kanal tanlash ───
@router.message(PostFlow.matn_kutilmoqda)
async def handle_post_text(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    """Post matni + entity'larni saqlaydi va faol kanallar ro'yxatini ko'rsatadi."""
    text = message.text or message.caption
    if not text:
        await message.answer("Iltimos, post uchun matn yuboring.")
        return

    initial: dict[str, Any] = {
        _K_TEXT: text,
        _K_ENTITIES: _dump_entities(message.entities or message.caption_entities),
        _K_SELECTED: [],
    }
    await state.update_data(initial)

    async with session_scope() as session:
        channels = await ChannelRepo(session, tenant_id=tenant.tenant_id).active()

    if not channels:
        await state.clear()
        await message.answer(
            "Faol kanal topilmadi. Avval kanal ulang, so'ng /post ni qayta urinib ko'ring."
        )
        return

    await state.set_state(PostFlow.kanal_tanlash)
    await message.answer(
        "📡 Maqsad kanal(lar)ni tanlang:",
        reply_markup=_channels_keyboard(channels, selected=set()),
    )


# ─── 3) kanal toggle (multi-select) ───
@router.callback_query(PostFlow.kanal_tanlash, F.data.startswith(_CB_TOGGLE))
async def handle_channel_toggle(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    """Bitta kanalni tanlangan/tanlanmaganga aylantiradi va klaviaturani yangilaydi."""
    if not isinstance(callback.message, Message) or callback.data is None:
        await callback.answer()
        return

    try:
        channel_id = int(callback.data.removeprefix(_CB_TOGGLE))
    except ValueError:  # pragma: no cover — callback_data biz tuzganmiz
        await callback.answer()
        return

    data = await state.get_data()
    selected: set[int] = set(data.get(_K_SELECTED, []))
    if channel_id in selected:
        selected.discard(channel_id)
    else:
        selected.add(channel_id)
    await state.update_data({_K_SELECTED: sorted(selected)})

    async with session_scope() as session:
        channels = await ChannelRepo(session, tenant_id=tenant.tenant_id).active()

    await callback.message.edit_reply_markup(
        reply_markup=_channels_keyboard(channels, selected=selected)
    )
    await callback.answer()


# ─── 4) kanal tanlash tugadi -> jadval ───
@router.callback_query(PostFlow.kanal_tanlash, F.data == _CB_CHANNELS_DONE)
async def handle_channels_done(callback: CallbackQuery, state: FSMContext) -> None:
    """Kamida bitta kanal tanlanganini tekshiradi va jadval bosqichiga o'tadi."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    if not data.get(_K_SELECTED):
        await callback.answer("Kamida bitta kanal tanlang.", show_alert=True)
        return

    await state.set_state(PostFlow.jadval)
    await callback.message.edit_text(
        "⏰ Postni qachon chop etamiz?", reply_markup=_schedule_keyboard()
    )
    await callback.answer()


# ─── 5a) jadval: hozir -> preview ───
@router.callback_query(PostFlow.jadval, F.data == _CB_SCHED_NOW)
async def handle_schedule_now(callback: CallbackQuery, state: FSMContext) -> None:
    """ "Hozir" — rejasiz (DRAFT) saqlanadi; darrov preview ko'rsatiladi."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await state.update_data({_K_RUN_AT: None})
    await callback.answer()
    await _show_preview(callback.message, state)


# ─── 5b) jadval: rejalashtirish -> sana so'rash ───
@router.callback_query(PostFlow.jadval, F.data == _CB_SCHED_LATER)
async def handle_schedule_later(callback: CallbackQuery) -> None:
    """ "Rejalashtirish" — sana/vaqt (UTC) kiritishni so'raydi (holatda qoladi)."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await callback.message.edit_text(
        "🗓 Sana va vaqtni <code>YYYY-MM-DD HH:MM</code> ko'rinishida yuboring "
        "(UTC, masalan <code>2026-06-20 09:30</code>).",
        parse_mode=_PARSE_MODE,
    )
    await callback.answer()


# ─── 5c) jadval: kiritilgan sana -> preview ───
@router.message(PostFlow.jadval)
async def handle_schedule_input(message: Message, state: FSMContext) -> None:
    """Kiritilgan sanani tekshiradi va preview ko'rsatadi (xato bo'lsa qayta so'raydi)."""
    run_at = _parse_run_at(message.text or "")
    if run_at is None:
        await message.answer(
            "Format noto'g'ri. Namuna: <code>2026-06-20 09:30</code> (UTC).",
            parse_mode=_PARSE_MODE,
        )
        return
    if run_at <= datetime.now(UTC):
        await message.answer("Vaqt o'tmishda. Kelajakdagi sana/vaqt kiriting.")
        return

    await state.update_data({_K_RUN_AT: run_at.isoformat()})
    await _show_preview(message, state)


# ─── preview yordamchisi (matnni AYNAN xabar sifatida) ───
async def _show_preview(message: Message, state: FSMContext) -> None:
    """Saqlangan matn+entity'larni xabar sifatida yuboradi -> Telegram render = preview."""
    data = await state.get_data()
    body_text: str = data.get(_K_TEXT, "")
    entities = _load_entities(data.get(_K_ENTITIES, []))
    run_at_raw: str | None = data.get(_K_RUN_AT)

    await state.set_state(PostFlow.tasdiqlash)
    await message.answer("👁 Preview — quyidagi ko'rinishda chop etiladi:")
    await message.answer(
        body_text,
        entities=entities,
        parse_mode=None if entities else _PARSE_MODE,
    )

    when = (
        "⚡️ Hozir (qoralama sifatida saqlanadi)"
        if run_at_raw is None
        else f"🗓 Rejalashtirildi: {run_at_raw} (UTC)"
    )
    await message.answer(when, reply_markup=_confirm_keyboard())


# ─── 6) tasdiqlash -> saqlash ───
@router.callback_query(PostFlow.tasdiqlash, F.data == _CB_CONFIRM)
async def handle_confirm(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    """Postni saqlaydi: ``PostRepo`` + kanallar ``PostTargetRepo`` + reja ``ScheduleRepo``."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    body_text: str = data.get(_K_TEXT, "")
    entities_raw: list[Any] = list(data.get(_K_ENTITIES, []))
    selected: list[int] = list(data.get(_K_SELECTED, []))
    run_at_raw: str | None = data.get(_K_RUN_AT)

    if not body_text or not selected:  # pragma: no cover — oqim buni kafolatlaydi
        await callback.answer("Ma'lumot to'liq emas, /post ni qayta boshlang.", show_alert=True)
        await state.clear()
        return

    author_id = callback.from_user.id
    scheduled = run_at_raw is not None
    status = PostStatus.SCHEDULED if scheduled else PostStatus.DRAFT

    async with session_scope() as session:
        post = await PostRepo(session, tenant_id=tenant.tenant_id).add(
            body_text=body_text,
            entities=entities_raw,
            parse_mode=_PARSE_MODE,
            status=status,
            author_id=author_id,
        )
        target_repo = PostTargetRepo(session, tenant_id=tenant.tenant_id)
        for channel_id in selected:
            await target_repo.add(post_id=post.id, channel_id=channel_id)

        if scheduled and run_at_raw is not None:
            await ScheduleRepo(session, tenant_id=tenant.tenant_id).add(
                post_id=post.id,
                run_at=datetime.fromisoformat(run_at_raw),
                timezone=_SCHEDULE_TZ,
            )
        post_id = post.id

    await state.clear()
    _log.info("post composed: id=%s status=%s targets=%d", post_id, status, len(selected))

    summary = f"✅ Post saqlandi (#{post_id}).\nHolat: {status.value} | Kanallar: {len(selected)}"
    if scheduled:
        summary += f"\n🗓 {run_at_raw} (UTC) da chop etiladi."
    else:
        summary += f"\nChop etish uchun: /post {post_id}"
    await callback.message.edit_text(summary)
    await callback.answer("Saqlandi")


# ─── bekor qilish (har bosqichda) ───
@router.callback_query(F.data == _CB_CANCEL)
async def handle_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Composer'ni bekor qiladi va FSM'ni tozalaydi."""
    await state.clear()
    if isinstance(callback.message, Message):
        await callback.message.edit_text("❌ Bekor qilindi.")
    await callback.answer()
