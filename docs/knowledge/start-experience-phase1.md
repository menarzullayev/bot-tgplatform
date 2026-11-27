# Bosqich 1 — /start Rich welcome (qabul qilingan qarorlar)

> Qabul qilingan: 2026-06-14

## 8 ta qaror — xulosa

| # | Qaror | Tanlov |
|---|-------|--------|
| 1 | Template saqlash | **Hybrid** — platform default + `tenant.settings.start_rich` |
| 2 | Rich fallback | **Yo'q** — faqat `sendRichMessage` (Bot API 10.1) |
| 3 | Customizable view'lar | **Barcha 5** — staff_home, checklist, customer, signup, intent/marketplace |
| 4 | WebApp URL | **Slug-based** — `{WEBAPP_BASE_URL}/{slug}` + override |
| 5 | WebApp ko'rinishi | **Barcha rollar** |
| 6 | Styled buttons | **Template JSON** — `style`, `icon_custom_emoji_id` |
| 7 | Tugma actions | **Fixed turlar** + tenant **order/hidden** |
| 8 | Ko'p til | **`start_rich.{lang}.{view_key}`** per lang |

## Dinamik boshqaruv — ha, to'liq nazorat

Owner/admin quyidagilarni **kod o'zgartirmasdan** boshqaradi:

### `tenant.settings` schema

```json
{
  "webapp_url_override": "https://custom.example.com",
  "start_rich": {
    "uz": {
      "customer": {
        "html": "<h2>Salom, {name}!</h2><p>Bizning do'konimizga xush kelibsiz.</p>",
        "buttons": [
          {
            "id": "cust:ask",
            "label": "💬 Savol",
            "action": "callback",
            "callback_data": "cust:ask",
            "style": "primary"
          },
          {
            "id": "web_app",
            "label": "📱 Katalog",
            "action": "web_app",
            "style": "success"
          }
        ]
      }
    },
    "en": { "...": "..." }
  },
  "start_buttons": {
    "customer": {
      "order": ["web_app", "cust:ask", "cust:operator"],
      "hidden": ["cust:catalog"]
    }
  }
}
```

### Placeholder'lar (context)

| View | Placeholder'lar |
|------|-----------------|
| `staff_home` | `{name}`, `{channels}`, `{contacts}`, `{pending}`, `{onboarding_row}` |
| `staff_checklist` | `{done}`, `{total}`, `{checklist_lines}` |
| `customer` | `{name}` |
| `signup` | `{signup_body}` |
| `intent` | `{name}` |
| `marketplace` | — (dinamik tenant ro'yxati inline KB) |

### Fixed action ID'lar (o'zgartirilmaydi)

- `cust:ask`, `cust:operator`, `cust:catalog`
- `intent:owner`, `intent:customer`
- `onb:start`, `signup:apply`
- `nav:*` (staff home modul menyu)
- `web_app` (Mini App)
- `mkt:enter:{tenant_id}` (marketplace)

Tenant faqat **tartib**, **yashirish**, **label/style/emoji**, **HTML** ni o'zgartiradi.

## Kod arxitekturasi

```
core/start/          — schema, defaults, resolver, webapp URL
core/telegram/rich_message.py — sendRichMessage + styled markup
bot/routing.py       — StartView (view_key + context)
bot/start_delivery.py — Rich yuborish
bot/start_dispatch.py — tenant slug/settings yuklash
```

## Env

```bash
WEBAPP_BASE_URL=https://app.tgplatform.com
```

## Keyingi (Phase 1.5)

- ~~Mini App UI: start template editor~~ ✅ `webapp/` + `/start-templates` API
- `/settings` buyrug'i orqali JSON tahrirlash (bot ichida)

### Template Editor ishga tushirish

```bash
# API + Mini App static
python3 -m tgplatform.api.main

# Brauzer (dev)
http://localhost:8000/app/platform/
```

**API:** `/start-templates/*` (ADMIN+ JWT)  
**Auth:** `POST /auth/webapp/{slug}` (Telegram initData) yoki dev: `POST /auth/dev/{slug}`

**UI:** `claudeDesign` dizayn tokenlari — sidebar, 2-ustun editor + Telegram preview wall.
