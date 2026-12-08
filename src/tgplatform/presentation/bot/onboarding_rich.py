"""Onboarding wizard — Rich Message (persona qadam va keyingi qadamlar)."""

from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup

from tgplatform.modules.ai.domain.persona import recommended_persona_tone
from tgplatform.shared.i18n import t
from tgplatform.shared.i18n.industry_emojis import (
    industry_emoji_alt,
    industry_icon_id,
    tg_emoji_html,
    ui_emoji_alt,
)
from tgplatform.shared.telegram.rich_message import (
    edit_rich_message,
    markup_to_api_dict,
    send_rich_message,
)
from tgplatform.shared.templates import PERSONA_TONES, IndustryCode, PersonaTone, get_template

_log = logging.getLogger(__name__)

ONB_MSG_ID_KEY = "onboarding_wizard_message_id"
WIZARD_TOTAL_STEPS = 5

__all__ = [
    "ONB_MSG_ID_KEY",
    "WIZARD_TOTAL_STEPS",
    "build_persona_step_html",
    "persona_samples_html",
    "progress_dots",
    "show_onboarding_rich",
]


def progress_dots(current: int, total: int = WIZARD_TOTAL_STEPS) -> str:
    n = max(1, min(current, total))
    return "●" * n + "○" * (total - n)


def _industry_label(industry: str, lang: str) -> str:
    try:
        code = IndustryCode(industry)
    except ValueError:
        code = IndustryCode.OTHER
    return t(f"industry.{code.value}", lang)


def _persona_ui_key(tone: PersonaTone) -> str:
    return f"persona_{tone.value}"


def _persona_tone_label_html(lang: str, tone: PersonaTone) -> str:
    ui_key = _persona_ui_key(tone)
    alt = ui_emoji_alt(ui_key)
    icon = tg_emoji_html(alt, ui_key=ui_key)
    label = t(f"wizard.persona_btn.{tone.value}", lang)
    return f"{icon} {label}"


def _persona_sample_html(lang: str, tone: PersonaTone) -> str:
    if tone is PersonaTone.FRIENDLY:
        smile = tg_emoji_html("😊", ui_key="persona_friendly")
        return t(f"wizard.persona.sample.{tone.value}", lang, smile=smile)
    return t(f"wizard.persona.sample.{tone.value}", lang)


def persona_samples_html(lang: str, *, industry: str) -> str:
    """Tavsiya etilgan ohin uchun namuna + qolganlari tugmalarda."""
    recommended = recommended_persona_tone(industry)
    question = t("wizard.persona.sample_question", lang)
    label = _persona_tone_label_html(lang, recommended)
    sample = _persona_sample_html(lang, recommended)
    main = f"<p><b>{label}</b><br/><i>{question}</i><br/>→ {sample}</p>"
    hint = t("wizard.persona_samples_more", lang, count=len(PERSONA_TONES))
    return main + f"<p><i>{hint}</i></p>"


def _industry_line_html(industry: str, tenant_name: str, lang: str) -> str:
    industry_label = _industry_label(industry, lang)
    icon_id = industry_icon_id(industry)
    if icon_id:
        alt = industry_emoji_alt(industry)
        icon = tg_emoji_html(alt, icon_id=icon_id)
        return f"<p>{icon} <b>{industry_label}</b> · {tenant_name}</p>"
    tmpl = get_template(industry)
    return f"<p>{tmpl.icon} <b>{industry_label}</b> · {tenant_name}</p>"


def _ready_block_html(
    lang: str,
    *,
    ready_name: str,
    ready_slug: str,
) -> str:
    check = tg_emoji_html("✅", ui_key="confirm")
    text = t(
        "wizard.persona_ready_text",
        lang,
        name=ready_name,
        slug=ready_slug,
    )
    return f"<p>{check} {text}</p>"


def _recommend_hint_html(lang: str, industry: str) -> str:
    recommended = recommended_persona_tone(industry)
    tone_line = _persona_tone_label_html(lang, recommended)
    bulb = tg_emoji_html("💡", ui_key="bulb")
    text = t("wizard.persona_recommend_text", lang, tone_line=tone_line)
    return f"<p><i>{bulb} {text}</i></p>"


def build_persona_step_html(
    lang: str,
    *,
    industry: str,
    tenant_name: str,
    from_platform_setup: bool = False,
    ready_name: str | None = None,
    ready_slug: str | None = None,
) -> str:
    """2/5 — AI ohini: kontekst, tavsiya, namunalar."""
    industry_line = _industry_line_html(industry, tenant_name, lang)

    ready_block = ""
    if from_platform_setup and ready_name and ready_slug:
        ready_block = _ready_block_html(
            lang,
            ready_name=ready_name,
            ready_slug=ready_slug,
        )

    step_note = (
        t("wizard.persona_step1_done", lang)
        if from_platform_setup
        else t("wizard.persona_step_intro", lang, num=2, total=WIZARD_TOTAL_STEPS)
    )

    robot = tg_emoji_html("🤖", ui_key="robot")
    title = f"{robot} {t('wizard.persona_title', lang)}"

    body = t(
        "wizard.persona_body",
        lang,
        step_note=step_note,
        ready_block=ready_block,
        industry_line=industry_line,
        recommend_hint=_recommend_hint_html(lang, industry),
        samples_html=persona_samples_html(lang, industry=industry),
        title=title,
    )
    header = f"<p>{progress_dots(2)}</p><h2>{t('wizard.title', lang)}</h2>"
    return f"{header}{body}"


def build_wizard_step_html(lang: str, step: int, body: str) -> str:
    return f"<p>{progress_dots(step)}</p><h2>{t('wizard.title', lang)}</h2>{body}"


async def show_onboarding_rich(
    bot: Bot,
    chat_id: int,
    state: FSMContext,
    html: str,
    *,
    reply_markup: InlineKeyboardMarkup | None = None,
    force_message_id: int | None = None,
) -> int:
    """Onboarding wizard xabari — Rich send/edit."""
    markup = markup_to_api_dict(reply_markup) if reply_markup is not None else None
    token = bot.token
    data = await state.get_data()
    message_id = force_message_id or data.get(ONB_MSG_ID_KEY)

    if message_id is not None:
        try:
            await edit_rich_message(
                token,
                chat_id,
                int(message_id),
                html,
                reply_markup=markup,
            )
            mid = int(message_id)
            await state.update_data({ONB_MSG_ID_KEY: mid})
            return mid
        except Exception:
            _log.warning("onboarding rich edit xato, yangi xabar", exc_info=True)

    result = await send_rich_message(token, chat_id, html, reply_markup=markup)
    mid = int(result.get("message_id", 0))
    if mid:
        await state.update_data({ONB_MSG_ID_KEY: mid})
    return mid
