"""Characterization of core/userbot/local_store before the L3 move (0008.17).

Pins plaintext session file naming, save/load/clear of login state and the index.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tgplatform.modules.userbot.infrastructure import local_store


@pytest.fixture
def userbots_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(local_store, "USERBOTS_DIR", tmp_path)
    monkeypatch.setattr(local_store, "INDEX_FILE", tmp_path / "index.json")
    return tmp_path


def test_session_path_uses_digits_only(userbots_dir: Path) -> None:
    assert local_store.phone_digits(" +998 90-1 ") == "998901"
    assert local_store.session_path("+998 90-1") == userbots_dir / "998901.session.txt"
    assert local_store.login_state_path("+998 90-1") == userbots_dir / "_login_998901.json"


def test_save_then_load_session_and_index(userbots_dir: Path) -> None:
    local_store.save_session(phone="+998901", session_string="SESS", telegram_id=7)
    assert local_store.load_session_string("+998901") == "SESS"
    assert local_store.get_account("+998901") is not None
    assert len(local_store.list_accounts()) == 1


def test_login_state_roundtrip_and_clear(userbots_dir: Path) -> None:
    local_store.write_login_state("+998901", phone_code_hash="HASH")
    state = local_store.read_login_state("+998901")
    assert state is not None
    assert state["hash"] == "HASH"
    assert state["phone"] == "+998901"
    local_store.clear_login_state("+998901")
    assert local_store.read_login_state("+998901") is None


def test_missing_session_returns_none(userbots_dir: Path) -> None:
    assert local_store.load_session_string("+1") is None
