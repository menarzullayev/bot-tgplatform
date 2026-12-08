# Agentlar uchun qoidalar

Bu repozitoriyada ishlaydigan agentlar (AI yoki odam) uchun qisqa qoidalar.

## Tuzilma (L3)
- `src/tgplatform/modules/<feature>/{domain,application,infrastructure,presentation}` — biznes featurelar.
  `domain` hech qanday tashqi qatlamni import qilmaydi (`[tool.importlinter]` tekshiradi).
- `src/tgplatform/shared/` — config, db, i18n (`locales/<lang>/messages.ftl`), telegram, tenancy, models.
- `src/tgplatform/presentation/{bot,api}` — aiogram va FastAPI; `runtime/userbot` — MTProto jarayon.
- Paket nomini o'zgartirmang; faqat qatlamlar orasida ko'chiring.

## Buyruqlar
```bash
uv sync --frozen --all-extras --all-groups
uv run ruff format --check . && uv run ruff check .
uv run mypy
uv run pytest -q
uv run --with import-linter==2.17 lint-imports
```

## Qoidalar
- `# type: ignore` faqat sabab izohi bilan va tor kod uchun; ortiqcha `ignore` qo'shmang.
- Loglar structlog orqali; CLI chiqishi (`print`) faqat operator skriptlarida.
- Tenant-scoped repo'lar `tenant_id` siz yaratilmaydi.
- Sirlar `.env` orqali; kodga yoki testga haqiqiy token yozmang.
- Commit: Conventional Commits, AI attribution yo'q.
