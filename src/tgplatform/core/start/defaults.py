"""Platform default Rich welcome HTML + tugmalar (hybrid: tenant override mumkin)."""

from __future__ import annotations

from tgplatform.core.i18n import CORE_LANGS
from tgplatform.core.start.types import StartButtonSpec, StartRichTemplate, StartViewKey

# HTML — {name}, {channels}, {contacts}, {pending}, {done}, {total}, {business} placeholderlari.
_DEFAULTS: dict[StartViewKey, dict[str, StartRichTemplate]] = {
    "root_home": {
        "uz": StartRichTemplate(
            html=(
                "<h2>🛡 ROOT Admin</h2>"
                "<p>Salom, {name}!</p>"
                "<p><b>Platform holati</b></p>"
                "<table>"
                "<tr><td>🏢 Tenantlar</td><td>{tenants}</td></tr>"
                "<tr><td>👥 Tenant foydalanuvchilari</td><td>{tenant_users}</td></tr>"
                "<tr><td>📱 Ulangan accountlar</td><td>{linked_accounts}</td></tr>"
                "<tr><td>👤 Account egalari</td><td>{linked_owners}</td></tr>"
                "<tr><td>✅ Faol accountlar</td><td>{active_accounts}</td></tr>"
                "</table>"
                "<p>Platform, tenantlar va barcha foydalanuvchi accountlarini boshqaring.</p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="root:stats",
                    label="📊 Stat yangilash",
                    action="callback",
                    callback_data="root:stats",
                    style="primary",
                ),
                StartButtonSpec(
                    id="root:owners",
                    label="👤 Account egalari",
                    action="callback",
                    callback_data="root:owners",
                ),
                StartButtonSpec(
                    id="root:all",
                    label="📋 Barcha accountlar",
                    action="callback",
                    callback_data="root:all",
                ),
                StartButtonSpec(
                    id="web_app",
                    label="🌐 Admin WebApp",
                    action="web_app",
                    style="success",
                ),
            ],
        ),
    },
    "staff_home": {
        "uz": StartRichTemplate(
            html=(
                "<h2>👋 Salom, {name}!</h2>"
                "<p><b>📊 Holat</b></p>"
                "<table>"
                "<tr><td>📣 Kanallar</td><td>{channels}</td></tr>"
                "<tr><td>👥 Kontaktlar</td><td>{contacts}</td></tr>"
                "<tr><td>🔔 Yangi so'rovlar</td><td>{pending}</td></tr>"
                "{onboarding_row}"
                "</table>"
                "<p>Quyidagi menyudan boshqaruv modulini tanlang:</p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="web_app",
                    label="🚀 Boshqaruv paneli",
                    action="web_app",
                    style="primary",
                ),
            ],
        ),
    },
    "staff_checklist": {
        "uz": StartRichTemplate(
            html=(
                "<h2>🚀 Workspace'ingizni sozlaymiz ({done}/{total})</h2>"
                "<p>{checklist_lines}</p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="onb:start",
                    label="▶️ Davom etish",
                    action="callback",
                    callback_data="onb:start",
                    style="primary",
                ),
                StartButtonSpec(
                    id="web_app",
                    label="🚀 Boshqaruv paneli",
                    action="web_app",
                    style="success",
                ),
            ],
        ),
    },
    "customer": {
        "uz": StartRichTemplate(
            html=(
                "<h2>Assalomu alaykum, {name}!</h2>"
                "<p>Sizga qanday yordam bera olaman?</p>"
                "<p><i>Savolingizni shu yerga yozing — darhol javob beraman. "
                "Yoki quyidagi tugmalardan foydalaning.</i></p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="cust:ask",
                    label="💬 Savol berish",
                    action="callback",
                    callback_data="cust:ask",
                    style="primary",
                ),
                StartButtonSpec(
                    id="cust:operator",
                    label="👤 Operator",
                    action="callback",
                    callback_data="cust:operator",
                ),
                StartButtonSpec(
                    id="cust:catalog",
                    label="🛍 Katalog",
                    action="callback",
                    callback_data="cust:catalog",
                ),
                StartButtonSpec(
                    id="web_app",
                    label="📱 Mini App",
                    action="web_app",
                    style="success",
                ),
            ],
        ),
    },
    "signup": {
        "uz": StartRichTemplate(
            html="<h2>📋 Workspace holati</h2><p>{signup_body}</p>",
            buttons=[
                StartButtonSpec(
                    id="signup:apply",
                    label="🔄 Qayta yuborish",
                    action="callback",
                    callback_data="signup:apply",
                    style="primary",
                ),
                StartButtonSpec(
                    id="web_app",
                    label="📱 Mini App",
                    action="web_app",
                ),
            ],
        ),
    },
    "intent": {
        "uz": StartRichTemplate(
            html=(
                "<h2>Botdan qanday foydalanmoqchisiz?</h2>"
                "<p>Workspace ochish yoki mijoz sifatida savol berishni tanlang.</p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="intent:owner",
                    label="🏢 Workspace ochaman",
                    action="callback",
                    callback_data="intent:owner",
                    style="primary",
                ),
                StartButtonSpec(
                    id="intent:customer",
                    label="💬 Savolim bor / mijozman",
                    action="callback",
                    callback_data="intent:customer",
                    style="success",
                ),
                StartButtonSpec(
                    id="web_app",
                    label="📱 Mini App",
                    action="web_app",
                ),
            ],
        ),
    },
    "marketplace": {
        "uz": StartRichTemplate(
            html=(
                "<h2>🏪 Marketplace</h2>"
                "<p>Quyidagi workspace'lardan birini tanlang yoki o'zingiz oching:</p>"
            ),
            buttons=[
                StartButtonSpec(
                    id="web_app",
                    label="📱 Mini App",
                    action="web_app",
                    style="primary",
                ),
            ],
        ),
    },
}

# Inglizcha nusxalar (qisqa).
_EN: dict[StartViewKey, StartRichTemplate] = {
    "root_home": StartRichTemplate(
        html=(
            "<h2>🛡 ROOT Admin</h2>"
            "<p>Hello, {name}!</p>"
            "<p><b>Platform status</b></p>"
            "<table>"
            "<tr><td>🏢 Tenants</td><td>{tenants}</td></tr>"
            "<tr><td>👥 Tenant users</td><td>{tenant_users}</td></tr>"
            "<tr><td>📱 Linked accounts</td><td>{linked_accounts}</td></tr>"
            "<tr><td>👤 Account owners</td><td>{linked_owners}</td></tr>"
            "<tr><td>✅ Active accounts</td><td>{active_accounts}</td></tr>"
            "</table>"
            "<p>Manage platform, tenants, and all user linked accounts.</p>"
        ),
        buttons=_DEFAULTS["root_home"]["uz"].buttons,
    ),
    "staff_home": StartRichTemplate(
        html=(
            "<h2>👋 Hello, {name}!</h2>"
            "<p><b>📊 Status</b></p>"
            "<table>"
            "<tr><td>📣 Channels</td><td>{channels}</td></tr>"
            "<tr><td>👥 Contacts</td><td>{contacts}</td></tr>"
            "<tr><td>🔔 Pending signups</td><td>{pending}</td></tr>"
            "{onboarding_row}"
            "</table>"
            "<p>Choose a module from the menu below:</p>"
        ),
        buttons=_DEFAULTS["staff_home"]["uz"].buttons,
    ),
    "staff_checklist": StartRichTemplate(
        html=(
            "<h2>🚀 Setting up your workspace ({done}/{total})</h2>"
            "<p>{checklist_lines}</p>"
        ),
        buttons=[
            StartButtonSpec(
                id="onb:start",
                label="▶️ Continue",
                action="callback",
                callback_data="onb:start",
                style="primary",
            ),
            StartButtonSpec(
                id="web_app",
                label="🚀 Dashboard",
                action="web_app",
                style="success",
            ),
        ],
    ),
    "customer": StartRichTemplate(
        html=(
            "<h2>Hello, {name}!</h2>"
            "<p>How can I help you?</p>"
            "<p><i>Type your question here or use the buttons below.</i></p>"
        ),
        buttons=_DEFAULTS["customer"]["uz"].buttons,
    ),
    "signup": StartRichTemplate(
        html="<h2>📋 Workspace status</h2><p>{signup_body}</p>",
        buttons=_DEFAULTS["signup"]["uz"].buttons,
    ),
    "intent": StartRichTemplate(
        html=(
            "<h2>How would you like to use this bot?</h2>"
            "<p>Open a workspace or ask as a customer.</p>"
        ),
        buttons=_DEFAULTS["intent"]["uz"].buttons,
    ),
    "marketplace": StartRichTemplate(
        html=(
            "<h2>🏪 Marketplace</h2>"
            "<p>Pick a workspace below or open your own:</p>"
        ),
        buttons=_DEFAULTS["marketplace"]["uz"].buttons,
    ),
}

for key, tmpl in _EN.items():
    _DEFAULTS.setdefault(key, {})["en"] = tmpl

# ru, tg — uz defaultiga fallback (tenant per_lang override qiladi).
for lang in CORE_LANGS:
    if lang in ("uz", "en"):
        continue
    for view_key, by_lang in _DEFAULTS.items():
        by_lang.setdefault(lang, by_lang["uz"])


def get_platform_default(view_key: StartViewKey, lang: str) -> StartRichTemplate:
    by_lang = _DEFAULTS.get(view_key, {})
    return by_lang.get(lang) or by_lang.get("uz") or StartRichTemplate(html="<p>{name}</p>")
