# tgplatform — Bot API 9.1+ gap analysis va implementation roadmap

> Kod bazasi holati: 2026-06-14  
> Stack: aiogram 3, `core/models/content.py`, `bot/handlers/post.py`, `business.py`, `billing`

---

## Executive summary

tgplatform **RichText** ni hali **Bot API 5.x–7.x uslubida** (`text` + `entities` / HTML) ishlatadi.  
**Bot API 10.1** rasmiy **Rich Messages** (`sendRichMessage`, `RichBlock*`) — loyiha PRD'dagi "RichText post" uchun **to'g'ri yo'l**.

**Ustuvorlik:**
1. **P0** — Rich Messages (10.1) + streaming draft
2. **P1** — Stars `getMyStarBalance`, Business checklists, sendMessageDraft (AI)
3. **P2** — Managed bots (9.6), Guest mode (10.0), Advanced polls
4. **P3** — Gifts, Suggested posts, Channel DM topics, Member tags

---

## P0 — Rich Messages (Bot API 10.1)

### Hozir
```text
Post.body_text + Post.entities (JSON) → sendMessage(parse_mode=HTML)
post.py FSM — Telegram entity formatlash
```

### Kerak
| Vazifa | Fayl / modul |
|--------|----------------|
| `RichMessage` domain model | `core/models/content.py` — `rich_blocks: JSON` maydoni |
| RichText builder | `core/telegram/rich_message.py` (yangi) |
| `sendRichMessage` / draft | `core/raw_api` yoki aiogram custom method |
| `/post` FSM yangilash | `bot/handlers/post.py` — blok-based composer |
| AI stream | `core/ai/` — `sendRichMessageDraft` loop |
| Preview | RichMessage render (Telegram client preview) |

### Yangi API (to'liq ro'yxat)
- Methods: `sendRichMessage`, `sendRichMessageDraft`
- Types: `InputRichMessage`, `RichMessage`, `RichText*`, `RichBlock*`
- Message field: `rich_message`
- Inline: `InputRichMessageContent`

### Migration
- Eski postlar: HTML → RichBlock converter (paragraph + text runs)
- Yangi postlar: to'g'ridan-to'g'ri RichBlock JSON

---

## P1 — Business + AI + Billing

### 9.1 Checklists
- **Kerak agar:** business workflow task tracking
- Methods: `sendChecklist`, `editMessageChecklist`
- Handler: `bot/handlers/business.py` yoki yangi `checklist.py`
- **Hozir:** yo'q

### 9.1 getMyStarBalance
- **Kerak:** `/balance` ni server-side Stars bilan sync
- Fayl: `bot/handlers/billing_view.py`, `core/models/billing.py`
- **Hozir:** faqat `StarLedger` (local)

### 9.3 / 9.5 sendMessageDraft
- **Kerak:** AI customer chat streaming (`bot/handlers/customer.py`, intent flow)
- **Hozir:** to'liq javob tayyor bo'lgach `sendMessage`

### 9.3 Private forum topics
- **Kerak:** threaded AI (BotFather "Threaded Mode")
- `message_thread_id` private chatda
- **Hozir:** guruh topic'lari cheklangan

### 10.0 Business without Premium
- **Kerak:** ko'proq tenant business ulanishi
- **Hozir:** `business.py` — connection handler bor, Premium farqi dokumentatsiyada yangilash

---

## P2 — Platform / SaaS

### 9.6 Managed Bots
| Imkon | tgplatform mapping |
|-------|-------------------|
| `getManagedBotToken` | TenantBot token rotate |
| `ManagedBotUpdated` update | Webhook/polling re-register |
| `t.me/newbot/...` link | onboarding/signup flow |
| `savePreparedKeyboardButton` | Mini App (webapp/) |

**Hozir:** manual @BotFather + DB `TenantBot`

### 10.0 Guest mode
- Cross-chat bot queries — marketplace/monitor use case
- **Hozir:** yo'q

### 9.6 / 10.0 Advanced polls
- Moderation/survey moduli bo'lsa kerak
- **Hozir:** yo'q

---

## P3 — Ixtiyoriy / keyinroq

| Versiya | Feature | tgplatform |
|---------|---------|------------|
| 9.2 | Suggested posts, channel DM | marketplace monetization |
| 9.3 | Gifts API | billing/gifts moduli |
| 9.4 | Button style, custom emoji | `keyboards/menu.py` |
| 9.5 | Member tags | CRM/moderation |
| 10.0 | Live photos | content media |
| 10.1 | Join request WebApp | signup/onboarding |

---

## Texnik qarorlar

### aiogram 3 yangilanishi
- Bot API 10.1 types aiogram **3.x latest** da bo'lmasligi mumkin
- **Pattern:** `core/raw_api/telegram.py` → `call_raw(method, payload)` (mavjud `manage.py` da ishlatilgan)

### Test strategiyasi
- Unit: RichBlock JSON schema validation
- Integration: `call_raw` mock + probe script
- Manual: `@BugVectorBot` orqali sendRichMessage

### Hujjatlar
- Har implement qilingan versiya uchun `docs/knowledge/implemented/9.x.md` qo'shish
- Bu faylni yangilash

---

## Keyingi sprint (tavsiya)

1. `core/telegram/rich_message.py` — builder + `send_rich_message()` raw wrapper
2. `Post.rich_blocks` migration (Alembic)
3. `post.py` — bir blok (paragraph) MVP
4. AI handler — `sendRichMessageDraft` prototype
5. `getMyStarBalance` — `/balance` sync

---

## Agent ko'rsatmasi

Yangi feature yozayotganda:
1. `docs/knowledge/bot-api-9.1-plus-complete.md` dan versiyani tekshir
2. Raw API kerakmi — `core/raw_api` ishlat
3. RichText = **10.1 Rich Messages**, HTML entities emas (yangi kod uchun)
4. Business feature = **9.1+** business connection ID talab qiladi
