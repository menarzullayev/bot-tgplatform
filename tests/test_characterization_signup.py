"""Characterization of core/services/signup_auto before the L3 move (0008.17).

Pins the slug and reserved-name rules that signup approval relies on.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

import pytest

from tgplatform.modules.signup.application.auto import _is_reserved_name, _slugify


@pytest.mark.parametrize(
    ("name", "req_id", "expected"),
    [
        ("Hello World!", 5, "hello-world-5"),
        ("Ali Valiyev", 5, "ali-valiyev-5"),
        ("  ", 5, "ws-5"),
        ("Bo'lim 2", 5, "bo-lim-2-5"),
    ],
)
def test_slugify_pins_current_rules(name: str, req_id: int, expected: str) -> None:
    assert _slugify(name, req_id) == expected


def test_reserved_name_empty_is_reserved() -> None:
    assert _is_reserved_name("") is True
    assert _is_reserved_name("   ") is True


def test_reserved_name_first_token_squatting() -> None:
    assert _is_reserved_name("google") is True
    assert _is_reserved_name("Google something") is True
