# Detection patterns deliberately contain Cyrillic letters that resemble Latin
# ones; they are required to match Russian-language scam text. Suppress the
# "ambiguous unicode literal" lint (RUF001) file-wide.
# ruff: noqa: RUF001
"""Weighted scam/spam scoring and message fingerprinting.

Pure Python (stdlib only): no network, no Telegram, no AI, no global state.
Reused logic from the legacy modbot (``scam_score_and_hits`` /
``_fingerprint``), rewritten to the new stateless contract:

* :func:`scam_score` -- weighted score plus the list of triggered feature hits.
* :func:`fingerprint` -- stable sha256 of a normalized message prefix.
* :func:`action_for` -- maps a score to ``"ok"`` / ``"warn"`` / ``"ban"``.

Feature weights and detection patterns are module-level constants so they can
be inspected and tuned without touching the scoring logic.
"""

from __future__ import annotations

import hashlib
import re
from re import Pattern
from typing import Final

__all__ = [
    "SCAM_WEIGHTS",
    "action_for",
    "fingerprint",
    "scam_score",
]

# --------------------------------------------------------------------------- #
# Feature weights (CTO-recommended defaults, ported from the legacy modbot).
# Sum of all weights is intentionally > 1.0 so several features can stack and
# still saturate; callers clamp/threshold via ``action_for``.
# --------------------------------------------------------------------------- #
SCAM_WEIGHTS: Final[dict[str, float]] = {
    "bad_domain": 0.50,
    "dm_ls": 0.20,
    "gambling": 0.30,
    "18plus_hint": 0.25,
    "delivery": 0.20,
}

# Default action thresholds.
_BAN_THRESHOLD: Final[float] = 0.65

# --------------------------------------------------------------------------- #
# Detection patterns. Grouped by feature; first match per group scores once.
# --------------------------------------------------------------------------- #
_BAD_DOMAIN_PATTERNS: Final[tuple[Pattern[str], ...]] = (
    re.compile(r"\bbaccarat\.great-site\.net\b", re.IGNORECASE),
    re.compile(r"\bgreat-site\.net\b", re.IGNORECASE),
    re.compile(r"\bt\.me/tonplay\b", re.IGNORECASE),
)

_DM_PATTERNS: Final[tuple[Pattern[str], ...]] = (
    re.compile(r"\bпиши\s*в\s*лс\b", re.IGNORECASE),
    re.compile(r"\bпиши\s*в\s*личк(?:у|е)\b", re.IGNORECASE),
    re.compile(r"\bв\s*лс\b", re.IGNORECASE),
    re.compile(r"\bв\s*личку\b", re.IGNORECASE),
    re.compile(r"\bз(?:а)?п(?:и)?ш(?:и|ите)\s*в\s*лс\b", re.IGNORECASE),
)

_18PLUS_PATTERNS: Final[tuple[Pattern[str], ...]] = (
    re.compile(r"\b(?:18\+|17\+)\b", re.IGNORECASE),
    re.compile(r"\b18\s*г\.\b", re.IGNORECASE),
    re.compile(r"\bporn(?:o|о)?\b", re.IGNORECASE),
    re.compile(r"\bnsfw\b", re.IGNORECASE),
)

_GAMBLING_PATTERNS: Final[tuple[Pattern[str], ...]] = (
    re.compile(r"\bbaccarat\b", re.IGNORECASE),
    re.compile(r"\bлотере(?:я|и)\b", re.IGNORECASE),
    re.compile(r"\bвыиграл(?:и)?\b", re.IGNORECASE),
    re.compile(r"\bвыигра(?:л|ла|ем)\b", re.IGNORECASE),
    re.compile(r"\b250\s*k\b", re.IGNORECASE),
    re.compile(r"\bиграю\s*туг\b", re.IGNORECASE),
)

_DELIVERY_PATTERNS: Final[tuple[Pattern[str], ...]] = (
    re.compile(r"\bкурьер(?:ы|а|ов)?\b", re.IGNORECASE),
    re.compile(r"\bдостав(?:ка|ить|ки)\b", re.IGNORECASE),
    re.compile(r"\bпoиcк\b", re.IGNORECASE),
    re.compile(r"\bпоис(?:к|кa|кi)\b", re.IGNORECASE),
    re.compile(r"\bперевез(?:ти|ем)\b", re.IGNORECASE),
    re.compile(r"\bпереезд\b", re.IGNORECASE),
)

# (feature_key, patterns) in the order features are evaluated.
_FEATURE_GROUPS: Final[tuple[tuple[str, tuple[Pattern[str], ...]], ...]] = (
    ("bad_domain", _BAD_DOMAIN_PATTERNS),
    ("dm_ls", _DM_PATTERNS),
    ("18plus_hint", _18PLUS_PATTERNS),
    ("gambling", _GAMBLING_PATTERNS),
    ("delivery", _DELIVERY_PATTERNS),
)

_URL_RE: Final[Pattern[str]] = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_DIGITS_RE: Final[Pattern[str]] = re.compile(r"\d+")
_WS_RE: Final[Pattern[str]] = re.compile(r"\s+")

_FINGERPRINT_MAX_LEN: Final[int] = 120


def _extract_links_blob(text: str) -> str:
    """Return matched URLs joined into a single blob for pattern scanning."""
    return " ".join(_URL_RE.findall(text))


def scam_score(text: str) -> tuple[float, list[str]]:
    """Return the weighted scam score and the list of triggered feature hits.

    Each feature group contributes its weight at most once. Both the message
    body and an extracted URL blob are scanned so domain hits inside links are
    caught even when surrounded by punctuation.
    """
    hits: list[str] = []
    if not text:
        return 0.0, hits

    blob = f"{text} {_extract_links_blob(text)}"

    score = 0.0
    for feature, patterns in _FEATURE_GROUPS:
        if any(pattern.search(blob) for pattern in patterns):
            score += SCAM_WEIGHTS[feature]
            hits.append(feature)

    return score, hits


def fingerprint(text: str) -> str:
    """Return a stable sha256 hex digest of the normalized message prefix.

    Normalization lowercases, strips URLs, collapses digit runs to ``#`` and
    whitespace to single spaces, then truncates to the first 120 characters so
    near-duplicate spam (varying numbers/links) maps to the same fingerprint.
    """
    normalized = (text or "").lower()
    normalized = _URL_RE.sub("", normalized)
    normalized = _DIGITS_RE.sub("#", normalized)
    normalized = _WS_RE.sub(" ", normalized).strip()
    normalized = normalized[:_FINGERPRINT_MAX_LEN]
    return hashlib.sha256(normalized.encode("utf-8", errors="ignore")).hexdigest()


def action_for(score: float, threshold: float = 0.5) -> str:
    """Map a scam score to an action: ``"ok"``, ``"warn"`` or ``"ban"``.

    * ``score >= 0.65`` -> ``"ban"``.
    * ``score >= threshold`` -> ``"warn"``.
    * otherwise -> ``"ok"``.
    """
    if score >= _BAN_THRESHOLD:
        return "ban"
    if score >= threshold:
        return "warn"
    return "ok"
