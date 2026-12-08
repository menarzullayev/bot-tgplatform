"""Tenant AI persona — tavsiya va system prompt."""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.ai.domain.persona import (
    build_tenant_system_prompt,
    recommended_persona_tone,
    resolve_persona_tone,
)
from tgplatform.shared.i18n import load_catalog, seed_translations, t
from tgplatform.shared.templates import IndustryCode, PersonaTone


@pytest_asyncio.fixture(autouse=True)
async def _i18n(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_recommended_tone_it_tech() -> None:
    assert recommended_persona_tone(IndustryCode.IT_TECH) == PersonaTone.CONCISE


def test_recommended_tone_clinic_formal() -> None:
    assert recommended_persona_tone(IndustryCode.CLINIC) == PersonaTone.EMPATHETIC


def test_resolve_persona_tone_from_settings() -> None:
    assert resolve_persona_tone({"ai_persona_tone": "formal"}) == PersonaTone.FORMAL


def test_build_tenant_system_prompt_includes_base_and_tone(session: AsyncSession) -> None:
    prompt = build_tenant_system_prompt(
        {"industry": "it_tech", "ai_persona_tone": "concise"},
        "uz",
    )
    assert t("persona.base.it_tech", "uz")[:20] in prompt
    assert t("persona.tone.concise", "uz")[:15] in prompt


def test_build_tenant_system_prompt_includes_greeting(session: AsyncSession) -> None:
    prompt = build_tenant_system_prompt(
        {
            "industry": "other",
            "ai_persona_tone": "friendly",
            "greeting": "Salom!",
        },
        "uz",
    )
    assert "Salom!" in prompt
