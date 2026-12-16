# Telegram Bot Platform — offline docs

Manba: https://core.telegram.org/bots

Yangilash:

```bash
bash scripts/sync-telegram-bot-docs.sh
```

## Struktura

| Papka / fayl | Tavsif |
|--------------|--------|
| `html/` | Asl HTML nusxalar |
| `markdown/` | Markdown (offline o'qish) |
| `markdown/bots-api.md` | **To'liq Bot API reference** (~791 KB HTML) |
| `markdown/bots-api-changelog.md` | Changelog (2015 – 2026) |
| `markdown/changelog-by-version/` | Har **Bot API X.Y** alohida fayl |
| `markdown/changelog-by-version/INDEX-9.1-plus.md` | **9.1+ yangi o'zgarishlar indeksi** |
| **`knowledge/`** | **AI/dasturchi bilim bazasi (9.1→10.1, tgplatform roadmap; rasmiy nusxa 10.5 gacha, 2026-12-16)** |

### Knowledge base (tgplatform uchun)

| Fayl | Tavsif |
|------|--------|
| [knowledge/README.md](./knowledge/README.md) | Indeks |
| [knowledge/bot-api-9.1-plus-complete.md](./knowledge/bot-api-9.1-plus-complete.md) | 9.1–10.1 to'liq xulosa |
| [knowledge/tgplatform-gap-analysis.md](./knowledge/tgplatform-gap-analysis.md) | Kod vs yangi API, prioritetlar |
| [knowledge/bot-api-9.1-plus-index.json](./knowledge/bot-api-9.1-plus-index.json) | JSON indeks |

Cursor agent qoidasi: `.cursor/rules/bot-api-9.1-plus.mdc`

## Sahifalar ro'yxati

| Fayl | URL |
|------|-----|
| `bots.md` | /bots |
| `bots-api.md` | /bots/api |
| `bots-api-changelog.md` | /bots/api-changelog |
| `bots-features.md` | /bots/features |
| `bots-webapps.md` | /bots/webapps |
| `bots-payments.md` | /bots/payments |
| `bots-payments-stars.md` | /bots/payments-stars |
| `bots-games.md` | /bots/games |
| `bots-inline.md` | /bots/inline |
| `bots-tutorial.md` | /bots/tutorial |
| `bots-faq.md` | /bots/faq |
| `bots-samples.md` | /bots/samples |
| `bots-self-signed.md` | /bots/self-signed |
| `bots-webhooks.md` | /bots/webhooks |

## Eslatma

- Faqat **Bot Platform** (`/bots/*`) — MTProto, Schema, Apps alohida.
- `api-changelog.md` (root) — avvalgi nusxa; yangi sync `markdown/bots-api-changelog.md`.
