"""Characterization of core/moderation before the L3 move (0008.17).

Pins the scam scoring, fingerprint normalisation and action thresholds.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

from tgplatform.modules.moderation.domain import scam


def test_plain_text_scores_zero() -> None:
    assert scam.scam_score("oddiy xabar") == (0.0, [])


def test_direct_message_solicitation_is_flagged() -> None:
    score, hits = scam.scam_score("пиши в лс заработок")
    assert score > 0
    assert "dm_ls" in hits


def test_fingerprint_ignores_case_and_spacing() -> None:
    assert scam.fingerprint("Hello   World") == scam.fingerprint("hello world")
    assert scam.fingerprint("bir xil matn") == scam.fingerprint("bir xil matn")


def test_action_thresholds() -> None:
    assert scam.action_for(0.9) == "ban"
    assert scam.action_for(0.5) == "warn"
    assert scam.action_for(0.1) == "ok"
