"""Characterization of core/ai guardrails and persona before the L3 move (0008.17).

Pins the escalation marker handling and the neutral-text guardrail result.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

from tgplatform.modules.ai.domain import guardrails


def test_escalation_marker_detection() -> None:
    assert guardrails.needs_escalation("[[ESCALATE]] salom") is True
    assert guardrails.needs_escalation("salom") is False
    assert guardrails.needs_escalation("") is False


def test_strip_escalate_keeps_text_without_marker() -> None:
    assert guardrails.strip_escalate("salom") == "salom"


def test_check_neutral_text_has_no_findings() -> None:
    assert guardrails.check("hello world", []) == []
    assert guardrails.check("just a message", None) == []
