# tgplatform

All-in-one, ko'p-ijarachilik (SaaS) **Telegram operatsion markazi** — Bot + Userbot +
Business chatbot + Mini App. Kontent (RichText), AI mijoz muloqoti, moderatsiya,
analitika, rozilik-asosli kuzatuv — modulli, `Mini App + bot` orqali boshqariladi.

> To'liq PRD: `~/.claude/plans/valiant-dancing-starfish.md` (50 bosqichli CTO-discovery).

## Stack
Python 3.12 · uv · SQLAlchemy 2 async + Alembic (DB-agnostik) · aiogram 3 (Bot+Business) ·
kurigram (Userbot) · FastAPI (API/Mini App) · Next.js (Webapp) · Anthropic Claude (AI).

## O'rnatish (dev)
```bash
uv sync --extra dev --extra runtime         # core + runtime dep'lar
cp .env.example .env                         # SECRET_ENCRYPTION_KEY, JWT_SECRET, API_ID/HASH, ANTHROPIC_API_KEY to'ldiring
uv run alembic upgrade head                  # SQLite (dev) sxemasini yaratadi
uv run pytest -q                             # 14 test
uv run ruff check . && uv run mypy src       # sifat darvozalari
```

## Ishga tushirish (dev)
```bash
uv run uvicorn tgplatform.api.main:create_app --factory --port 8000   # API + Mini App backend
uv run python -m tgplatform.bot                                       # Bot + Business (dev polling)
USERBOT_TENANT_ID=1 USERBOT_TOPIC_CHAT_ID=-100... uv run python -m tgplatform.userbot
```

## Production (systemd)
`deploy/systemd/*.service` → `~/.config/systemd/user/` ga nusxalang:
- `tgp-migrate.service` (oneshot, boshqalardan oldin) · `tgp-api` · `tgp-bot` ·
  `tgp-userbot@<tenant_id>` (template).

## DB swap (dev SQLite → prod Postgres/MySQL — "bir bosishda")
```bash
uv sync --extra runtime --extra postgres     # yoki --extra mysql
# .env: DATABASE_URL=postgresql+asyncpg://user:pass@host/db
uv run alembic upgrade head                   # bir xil migratsiyalar — kodsiz
```
Hech qanday app kodi o'zgarmaydi (barcha dialekt-farqlari `core/db` da yopilgan).

## Arxitektura
- `src/tgplatform/core/` — config · db (DB-agnostik engine, `BaseRepository`+upsert) ·
  tenancy (multi-tenant izolyatsiya, Fernet sirlar) · models (domain) · ai · telegram ·
  moderation · media · analytics · billing · raw_api (Bot API escape hatch).
- `src/tgplatform/{api,bot,userbot}/` — rol-applar (yupqa, core'ni iste'mol qiladi).
- `webapp/` — Next.js dashboard + Mini App (osint reuse) — *keyingi bosqich*.

## Sifat
- `tenant_id` izolyatsiya: scoped `BaseRepository` (cross-tenant query imkonsiz) + test.
- initData **server-side HMAC** + JWT (eski client-only teshik yopilgan) + test.
- DB-agnostik upsert SQLite/Postgres/MySQL — test (CI matritsa: SQLite+PG).
