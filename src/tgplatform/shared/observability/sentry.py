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
        before_send=before_send,
        # Handlers catch and log their errors: this is what sends them (level=None: no breadcrumbs).
        integrations=[LoggingIntegration(level=None, event_level=logging.ERROR)],
        # No frame variables, cookies, URL params, request bodies or queues (template guard).
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "http_bodies": [],
            "cookies": {"mode": "off"},
            "url_query_params": {"mode": "off"},
            "database_query_data": False,
            "queues": False,
        },
        max_breadcrumbs=0,
        auto_enabling_integrations=False,
        traces_sample_rate=0.0,
    )
    return True
