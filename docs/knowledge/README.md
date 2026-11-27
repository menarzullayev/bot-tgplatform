# tgplatform — Bot API knowledge base

Offline manbalar: `docs/markdown/bots-api.md`, `docs/markdown/changelog-by-version/`.

| Fayl | Maqsad |
|------|--------|
| [bot-api-9.1-plus-complete.md](./bot-api-9.1-plus-complete.md) | **9.1 → 10.1** barcha o'zgarishlar (to'liq) |
| [tgplatform-gap-analysis.md](./tgplatform-gap-analysis.md) | tgplatform kod bazasi vs yangi API — nima qilish kerak |
| [bot-api-9.1-plus-index.json](./bot-api-9.1-plus-index.json) | Mashina o'qishi uchun indeks (versiya, domain, priority) |
| [start-experience-phase1.md](./start-experience-phase1.md) | **/start Bosqich 1** — Rich welcome qarorlar + settings schema |
| [db-bootstrap-policy.md](./db-bootstrap-policy.md) | **DB/bootstrap** — schema-only startup, agent qoidalari, ROOT `/root` |

Yangilash: `bash scripts/sync-telegram-bot-docs.sh` → keyin changelog-by-version qayta generatsiya.

**Agentlar:** yangi Bot API ishlatishdan oldin shu papkani o'qing. **DB buyruqlarini** (`reset-db`, `bootstrap`, `sync`) faqat foydalanuvchi aniq so'raganda ishlating — [db-bootstrap-policy.md](./db-bootstrap-policy.md).
