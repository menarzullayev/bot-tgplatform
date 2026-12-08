"""Characterization of core/linked_accounts before the L3 move (0008.17).

Pins observable behaviour of the disk mirror, root admin list and phone helpers.
These must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from tgplatform.modules.linked_accounts.domain import root
from tgplatform.modules.linked_accounts.infrastructure import local_store, sync


def test_phone_digits_and_session_filename() -> None:
    assert local_store.phone_digits(" +998 90-123 ") == "99890123"
    assert local_store.session_filename(phone="+998 90 123", linked_telegram_id=7) == (
        "99890123.session.txt"
    )
    assert local_store.session_filename(phone=None, linked_telegram_id=7) == "id7.session.txt"
    assert local_store.session_filename(phone="++", linked_telegram_id=7) == "id7.session.txt"


def test_save_load_remove_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local_store, "LINKED_ACCOUNTS_DIR", tmp_path)

    local_store.save_local_account(
        owner_telegram_id=42,
        linked_telegram_id=1001,
        session_string="SESS-A",
        phone="+998 90 111 22 33",
        username="alice",
    )
    local_store.save_local_account(
        owner_telegram_id=42,
        linked_telegram_id=1002,
        session_string="SESS-B",
    )

    assert local_store.list_all_owners() == [42]
    assert len(local_store.list_owner_accounts(42)) == 2
    assert local_store.load_session_string(42, linked_telegram_id=1002) == "SESS-B"
    assert (
        local_store.load_session_string(42, phone="+998901112233", linked_telegram_id=1001)
        == "SESS-A"
    )

    local_store.remove_local_account(42, 1001)
    assert local_store.load_session_string(42, linked_telegram_id=1001) is None
    assert len(local_store.list_owner_accounts(42)) == 1

    local_store.remove_local_account(42, 1002)
    assert not local_store.index_path(42).exists()
    assert local_store.list_all_owners() == []


def test_list_all_owners_ignores_dirs_without_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(local_store, "LINKED_ACCOUNTS_DIR", tmp_path)
    (tmp_path / "7").mkdir()
    (tmp_path / "notes").mkdir()
    (tmp_path / "3").mkdir()
    (tmp_path / "3" / "index.json").write_text("[]", encoding="utf-8")
    assert local_store.list_all_owners() == [3]


def test_mirror_is_noop_when_plaintext_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(local_store, "LINKED_ACCOUNTS_DIR", tmp_path)
    monkeypatch.setattr(sync, "_plaintext_enabled", lambda: False)
    sync.remove_account_from_disk(42, 1001)  # must not raise, must not touch disk
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", frozenset()),
        ("1, 2;3,x", frozenset({1, 2, 3})),
        (" 10 ", frozenset({10})),
    ],
)
def test_root_telegram_ids_parsing(
    raw: str, expected: frozenset[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(root, "get_settings", lambda: SimpleNamespace(root_telegram_ids=raw))
    root.root_telegram_ids.cache_clear()
    try:
        assert root.root_telegram_ids() == expected
        assert root.is_root_admin(next(iter(expected), -1)) is bool(expected)
        assert root.is_root_admin(999_999) is False
    finally:
        root.root_telegram_ids.cache_clear()
