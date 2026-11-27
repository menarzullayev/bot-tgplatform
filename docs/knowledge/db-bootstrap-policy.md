# DB va bootstrap siyosati (qabul qilingan qarorlar)

## Qisqa qoidalar

| # | Qaror |
|---|--------|
| 1 | DB faqat `.env` → `DATABASE_URL` (kodda path hardcode yo'q) |
| 2 | Startup: **faqat schema** (`alembic upgrade head`), tenant/bot avto yaratilmaydi |
| 3 | **AI agent** `reset-db` / `--bootstrap` / `sync-linked-accounts` ni **faqat user so'raganda** ishlatsin |
| 4 | `reset-db` hozirgi kabi (destruktiv; `--bootstrap` ixtiyoriy) |
| 5 | Session: **dual-sync** (DB + `data/linked_accounts/{owner}/`) |
| 6 | ROOT ID workspace owner bo'lishi mumkin — kanal ulash va boshqalar oddiy kabi |
| 7 | `data/` runtime — `.gitignore` (repo faqat kod) |
| 8 | Bot startup moslashuvchan; ROOT: **`/start` = staff (agar owner)**, **`/root` = ROOT panel** |

## Tiklash

**Birinchi o'rnatish (Telegram ichida):**

1. DB bo'sh + `.env` da `MASTER_BOT_TOKEN` → `python3 -m tgplatform.bot`
2. ROOT `/start` → platform setup wizard → onboarding
3. CLI ixtiyoriy: `reset-db --bootstrap`

**Qo'lda (CLI):**

```bash
python3 -m tgplatform.manage migrate
python3 -m tgplatform.manage reset-db --bootstrap --owner-id <ID>
python3 -m tgplatform.manage sync-linked-accounts --owner-id <ID> --legacy-userbots
```

**Qayta sozlash:** ROOT `/setup` (onboarding qayta)

## ROOT routing

- **ROOT + workspace staff** → `/start` = staff home (checklist yoki dashboard)
- **ROOT + staff emas** → `/start` = intent / customer / marketplace (odatdagi oqim)
- **Har qanday ROOT** → `/root` = platform admin panel
