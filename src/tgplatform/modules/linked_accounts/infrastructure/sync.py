"""DB + ixtiyoriy lokal papka sync."""

from __future__ import annotations

from tgplatform.modules.linked_accounts.infrastructure import local_store
from tgplatform.modules.linked_accounts.infrastructure.models import UserLinkedAccount
from tgplatform.shared.config import get_settings


def _plaintext_enabled() -> bool:
    return get_settings().userbot_store_plaintext


def mirror_account_to_disk(
    account: UserLinkedAccount,
    *,
    session_string: str,
    phone: str | None = None,
) -> None:
    """DB yozuvini owner papkasiga nusxalaydi (USERBOT_STORE_PLAINTEXT=1)."""
    if not _plaintext_enabled():
        return
    method = (
        account.link_method.value
        if hasattr(account.link_method, "value")
        else str(account.link_method)
    )
    local_store.save_local_account(
        owner_telegram_id=int(account.owner_telegram_id),
        linked_telegram_id=int(account.linked_telegram_id),
        session_string=session_string,
        phone=phone,
        phone_masked=account.phone_masked,
        username=account.username,
        first_name=account.first_name,
        label=account.label,
        link_method=method,
        is_premium=bool(account.is_premium),
        media_chat_id=account.media_chat_id,
        media_chat_username=account.media_chat_username,
    )


def remove_account_from_disk(owner_telegram_id: int, linked_telegram_id: int) -> None:
    if not _plaintext_enabled():
        return
    local_store.remove_local_account(owner_telegram_id, linked_telegram_id)
