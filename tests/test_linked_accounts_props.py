"""Property tests for phone normalisation (0008.86: input validation)."""

from hypothesis import given
from hypothesis import strategies as st

from tgplatform.modules.linked_accounts.infrastructure.repo import normalize_phone


@given(st.from_regex(r"[0-9]{1,15}", fullmatch=True))
def test_normalize_phone_prefixes_plus_to_digits(digits: str) -> None:
    assert normalize_phone(digits) == "+" + digits


@given(st.text(min_size=1))
def test_normalize_phone_is_idempotent(raw: str) -> None:
    once = normalize_phone(raw)
    assert normalize_phone(once) == once
