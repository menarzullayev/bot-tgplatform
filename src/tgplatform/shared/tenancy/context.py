"""TenantContext — leaf modul (db'ga bog'liq emas, sikl yo'q).

Har so'rov/handler bitta TenantContext oladi; repolar shu orqali scoped bo'ladi.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class UserRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


_ROLE_RANK = {UserRole.VIEWER: 0, UserRole.OPERATOR: 1, UserRole.ADMIN: 2, UserRole.OWNER: 3}


@dataclass(frozen=True, slots=True)
class TenantContext:
    tenant_id: int
    user_id: int | None = None
    role: UserRole | None = None

    def has_at_least(self, role: UserRole) -> bool:
        if self.role is None:
            return False
        return _ROLE_RANK[self.role] >= _ROLE_RANK[role]
