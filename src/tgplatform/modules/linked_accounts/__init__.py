"""Platform user linked Telegram accounts (userbot sessions) — workspace'dan mustaqil."""

from tgplatform.modules.linked_accounts.domain.root import is_root_admin
from tgplatform.modules.linked_accounts.infrastructure.models import LinkMethod, UserLinkedAccount
from tgplatform.modules.linked_accounts.infrastructure.repo import (
    UserLinkedAccountRepo,
)

__all__ = [
    "LinkMethod",
    "UserLinkedAccount",
    "UserLinkedAccountRepo",
    "is_root_admin",
]
