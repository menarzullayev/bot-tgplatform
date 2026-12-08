"""Error reporting. Events are scrubbed before they leave the process (no tokens, no log args)."""

from __future__ import annotations

import logging
import re
from typing import Any

# Telegram bot token: "<bot id>:<secret>" — never sent to Sentry.
_TOKEN_RE = re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b")


def scrub(text: str) -> str:
    return _TOKEN_RE.sub("<redacted-token>", text)


def before_send(event: Any, _hint: Any) -> Any:  # sentry Event TypedDict; edited in place
    entry = event.get("logentry")
    if isinstance(entry, dict):
        if isinstance(entry.get("message"), str):
            entry["message"] = scrub(entry["message"])
        # Log arguments often hold user ids; they stay out of the report.
        entry["params"] = []
    for exc in (event.get("exception") or {}).get("values") or []:
        if isinstance(exc.get("value"), str):
            exc["value"] = scrub(exc["value"])
    return event


def init_sentry(dsn: str, environment: str) -> bool:
    """Starts Sentry when a DSN is configured; returns whether it is active."""
    if not dsn:
        return False
    import sentry_sdk
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        integrations=[LoggingIntegration(event_level=logging.ERROR)],
        before_send=before_send,
    )
    return True
