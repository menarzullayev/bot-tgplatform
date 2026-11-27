"""Platform user linked Telegram accounts (userbot sessions) — workspace'dan mustaqil."""

from tgplatform.core.linked_accounts.models import LinkMethod, UserLinkedAccount
from tgplatform.core.linked_accounts.repo import (
    UserLinkedAccountRepo,
)
from tgplatform.core.linked_accounts.root import is_root_admin

__all__ = [
    "LinkMethod",
    "UserLinkedAccount",
    "UserLinkedAccountRepo",
    "is_root_admin",
]
