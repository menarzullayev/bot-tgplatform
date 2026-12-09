# tgplatform

Ko'p-ijarachilik (SaaS) Telegram operatsion markazi: Bot (aiogram) + Userbot (kurigram) +
API (FastAPI) + Mini App. Har tenant o'z bot/userbot sessiyalari bilan ishlaydi; izolyatsiya
DB qatlamida (tenant-scoped repo) ta'minlanadi.

## Stack
Python 3.14 · uv · SQLAlchemy 2 async + Alembic · aiogram 3 · kurigram · FastAPI ·
structlog · Sentry · prometheus-client · Fluent (`fluent-runtime`) i18n.

## O'rnatish (dev)
```bash
uv sync --frozen --all-extras --all-groups   # barcha dep'lar (CI bilan bir xil)
cp .env.example .env                         # SECRET_ENCRYPTION_KEY, JWT_SECRET, API_ID/HASH, ...
uv run alembic upgrade head                  # SQLite (dev) sxemasi
uv run pytest -q                             # testlar (SQLite; DATABASE_URL bilan boshqa baza)
uv run ruff check . && uv run mypy           # sifat darvozalari
uv run --with import-linter==2.17 lint-imports  # qatlam shartnomalari
```

## Ishga tushirish (dev)
```bash
uv run uvicorn tgplatform.presentation.api.main:create_app --factory --port 8000   # API + Mini App
uv run python -m tgplatform.presentation.bot        # Bot (polling)
USERBOT_TENANT_ID=1 USERBOT_TOPIC_CHAT_ID=-100... uv run python -m tgplatform.runtime.userbot
```
Har bir jarayon `PROBE_PORT` ni o'zi oladi (dev default 8081); bir xil hostda portlar
turlicha bo'lishi kerak.

## Production (systemd)
`deploy/systemd/*.service` → `~/.config/systemd/user/` ga nusxalang:
- `tgp-migrate.service` (oneshot, boshqalardan oldin) · `tgp-api` · `tgp-bot` ·
  `tgp-userbot@<tenant_id>` (template).

## DB swap (SQLite → PostgreSQL / MySQL)
```bash
uv sync --frozen --all-extras --all-groups
# .env: DATABASE_URL=postgresql+asyncpg://user:pass@host/db   (yoki mysql+asyncmy://...)
uv run alembic upgrade head                  # bir xil migratsiyalar — kodsiz
```
Dialekt farqlari `shared/db` da yopilgan. CI `db-matrix` har uchala bazada (PostgreSQL 18,
MySQL 8.4, SQLite) testlarni yuritadi (0008.43).

## Arxitektura (L3)
- `src/tgplatform/modules/<feature>/` — `domain` (sof qoidalar), `application` (use-case'lar),
  `infrastructure` (DB, Telegram, disk), `presentation` (handler'lar). Featurelar:
  `linked_accounts`, `analytics`, `billing`, `signup`, `moderation`, `ai`, `start`,
  `platform_setup`, `userbot`.
- `src/tgplatform/shared/` — `config`, `db`, `i18n` (`locales/<lang>/messages.ftl` — platform
  default matnlari; tenant tahrirlagan matnlar DB'da), `telegram`, `raw_api`, `tenancy`,
  `models`, `observability`.
- `src/tgplatform/presentation/{bot,api}` — aiogram va FastAPI yuzalari (yupqa).
- `src/tgplatform/runtime/userbot` — MTProto jarayoni.
- `webapp/` — Next.js dashboard + Mini App (keyingi bosqich).

## Kuzatuv (0008.22)
- Loglar: structlog JSON (stdlib loglar ham shu formatda).
- Sentry: `SENTRY_DSN` bo'lsa; tokenlar va log argumentlari yuborilmaydi.
- `/health` (liveness), `/ready` (DB + oxirgi muvaffaqiyatli Telegram chaqiruvi < 5 daqiqa),
  `/metrics` (Prometheus) — faqat `127.0.0.1:PROBE_PORT`.
- Healthchecks heartbeat: `HC_PING_KEY` + `HC_SLUG` bo'lsa, `?create=1` bilan.
  Har jarayon o'z check'i: bot — `<HC_SLUG>`, API — `<HC_SLUG>-api`, userbot — `<HC_SLUG>-userbot`.
  Kalit bo'lmasa tekshiruv ishlaydi, lekin ping yuborilmaydi.

## Sifat
- `tenant_id` izolyatsiya: scoped repo (cross-tenant so'rov imkonsiz) + test.
- Testlar: 233 (PR3 holati); `diff-cover` PR'lar uchun ≥ 80%.
- Qoidalar va agentlar uchun: [AGENTS.md](AGENTS.md). Xavfsizlik: [SECURITY.md](SECURITY.md).
