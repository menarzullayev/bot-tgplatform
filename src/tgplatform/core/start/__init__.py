"""Start experience — Rich welcome, WebApp, styled buttons."""

from tgplatform.core.start.defaults import get_platform_default
from tgplatform.core.start.resolver import (
    apply_button_layout,
    render_start_html,
    resolve_button_layout,
    resolve_start_template,
)
from tgplatform.core.start.types import StartViewKey
from tgplatform.core.start.webapp import resolve_webapp_url

__all__ = [
    "StartViewKey",
    "apply_button_layout",
    "get_platform_default",
    "render_start_html",
    "resolve_button_layout",
    "resolve_start_template",
    "resolve_webapp_url",
]
