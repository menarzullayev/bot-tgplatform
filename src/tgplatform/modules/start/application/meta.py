"""Start template editor metadata — view'lar va fixed tugma katalogi."""

from __future__ import annotations

from tgplatform.modules.start.domain.types import StartViewKey

START_VIEW_KEYS: tuple[StartViewKey, ...] = (
    "root_home",
    "staff_home",
    "staff_checklist",
    "customer",
    "signup",
    "intent",
    "marketplace",
)

VIEW_LABELS: dict[StartViewKey, str] = {
    "root_home": "ROOT — platform admin",
    "staff_home": "Staff — bosh sahifa",
    "staff_checklist": "Staff — onboarding checklist",
    "customer": "Mijoz welcome",
    "signup": "Prospekt — signup holati",
    "intent": "Intent chooser",
    "marketplace": "Marketplace",
}

# Fixed action ID'lar — tenant faqat label/style/order/hidden o'zgartiradi.
VIEW_BUTTON_CATALOG: dict[StartViewKey, tuple[str, ...]] = {
    "root_home": ("root:stats", "root:owners", "root:all", "web_app"),
    "staff_home": ("web_app",),
    "staff_checklist": ("onb:start", "web_app"),
    "customer": ("cust:ask", "cust:operator", "cust:catalog", "web_app"),
    "signup": ("signup:apply", "web_app"),
    "intent": ("intent:owner", "intent:customer", "web_app"),
    "marketplace": ("web_app",),
}

DEFAULT_BUTTON_LABELS: dict[str, str] = {
    "root:stats": "📊 Stat yangilash",
    "root:owners": "👤 Account egalari",
    "root:all": "📋 Barcha accountlar",
    "web_app": "📱 Mini App",
    "onb:start": "▶️ Davom etish",
    "cust:ask": "💬 Savol berish",
    "cust:operator": "👤 Operator",
    "cust:catalog": "🛍 Katalog",
    "signup:apply": "🔄 Qayta yuborish",
    "intent:owner": "🏢 Workspace ochaman",
    "intent:customer": "💬 Mijozman",
}

HTML_PLACEHOLDERS: dict[StartViewKey, tuple[str, ...]] = {
    "root_home": (
        "name",
        "tenants",
        "tenant_users",
        "linked_accounts",
        "linked_owners",
        "active_accounts",
    ),
    "staff_home": ("name", "channels", "contacts", "pending", "onboarding_row"),
    "staff_checklist": ("done", "total", "checklist_lines"),
    "customer": ("name",),
    "signup": ("signup_body",),
    "intent": ("name",),
    "marketplace": (),
}
