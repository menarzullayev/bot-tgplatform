# Bot API 9.1 → 10.1 — to'liq bilim bazasi (tgplatform)

> Manba: `docs/markdown/changelog-by-version/bot-api-*.md`  
> Maqsad: AI agent va dasturchi uchun **bitta hujjat** — barcha yangi API'larni tushunish.

---

## 9.1 (2025-07-03)

### Checklists (Business)
| Tur | Nomi |
|-----|------|
| Types | `Checklist`, `ChecklistTask`, `InputChecklist`, `InputChecklistTask` |
| Message fields | `checklist`, `checklist_tasks_done`, `checklist_tasks_added` |
| Methods | `sendChecklist`, `editMessageChecklist` (business account nomidan) |

**Semantika:** Business bot foydalanuvchi nomidan checklist yuboradi/tahrirlaydi. Task done/added — service message.

### Gifts
- `OwnedGiftUnique.next_transfer_date`, `UniqueGiftInfo.last_resale_star_count`, `origin` += `"resale"`

### General
- Poll: max **12** option
- **`getMyStarBalance`** — bot o'z Stars balansini oladi
- `DirectMessagePriceChanged` service message
- WebApp: **`hideKeyboard()`**

---

## 9.2 (2025-08-15)

### Checklists
- `ReplyParameters.checklist_task_id`, `Message.reply_to_checklist_task_id`

### Channel Direct Messages (DM)
- `Chat.is_direct_messages`, `ChatFullInfo.parent_chat`
- `DirectMessagesTopic`, `Message.direct_messages_topic`
- **`direct_messages_topic_id`** parametri: sendMessage, sendPhoto, … sendMediaGroup, copy*, forward*

### Suggested Posts (monetizatsiya)
| Method | Vazifa |
|--------|--------|
| `approveSuggestedPost` | Tasdiqlash |
| `declineSuggestedPost` | Rad etish |

Types: `SuggestedPostParameters`, `SuggestedPostInfo`, `SuggestedPostPrice`, `SuggestedPostApproved`, `SuggestedPostApprovalFailed`, `SuggestedPostDeclined`, `SuggestedPostPaid`, `SuggestedPostRefunded`

- `Message.is_paid_post` — 24 soat o'chirmaslik (to'lov uchun)
- Admin: `can_manage_direct_messages` (promoteChatMember)

### Gifts
- `Gift.publisher_chat`, `UniqueGift.publisher_chat`

---

## 9.3 (2025-12-31)

### Private chat forum topics
- `User.has_topics_enabled`
- **`sendMessageDraft`** — partial message streaming (AI javoblar)
- `Message.message_thread_id`, `is_topic_message` — private chatda ham
- `message_thread_id` send* / forward* / copy* / sendChatAction / editForumTopic / deleteForumTopic / unpinAllForumTopicMessages
- `ForumTopic.is_name_implicit`

### Gifts (kengaytma)
- Methods: **`getUserGifts`**, **`getChatGifts`**
- `UniqueGiftInfo`: `last_resale_currency`, `last_resale_amount` (star_count o'rniga)
- `getBusinessAccountGifts`: `exclude_limited_upgradable`, `exclude_limited_non_upgradable`, `exclude_from_blockchain`
- Origin values: `gifted_upgrade`, `offer`
- Yangi fieldlar: `gift_upgrade_sent`, `gift_id`, `is_from_blockchain`, `personal_*_count`, `is_premium`, `is_upgrade_separate`, `UniqueGiftColors`, `GiftBackground`, `unique_gift_variant_count`, `unique_gift_number`, `gifts_from_channels`, `has_colors`, `colors`, `background`

### Miscellaneous
- Bot username disable (Fragment qo'shimcha username bo'lsa)
- `repostStory` (business accounts)
- `UserRating`, `ChatFullInfo.rating`
- Paid media max: **25000** Stars
- `ChatFullInfo.paid_message_star_count`, `unique_gift_colors`
- `message_effect_id` forwardMessage/copyMessage
- `ChecklistTask.completed_by_chat`

---

## 9.4 (2026-02-09)

- Custom emoji xabarlarida (bot owner Premium bo'lsa)
- **`createForumTopic`** private chatda
- BotFather Mini App: user topic yaratish/o'chirishni bloklash
- `User.allows_users_to_create_topics`
- Tugmalar: `icon_custom_emoji_id`, **`style`** (KeyboardButton, InlineKeyboardButton)
- `ChatOwnerLeft`, `ChatOwnerChanged` service messages
- **`setMyProfilePhoto`**, **`removeMyProfilePhoto`**
- `Video.qualities` (`VideoQuality`)
- **`getUserProfileAudios`**, `ChatFullInfo.first_profile_audio`
- Gifts: `UniqueGiftModel.rarity`, `UniqueGift.is_burned`

---

## 9.5 (2026-02-09)

- Entity type **`date_time`**
- **`sendMessageDraft`** — barcha botlar uchun (9.3 da cheklangan edi)
- Member **tags**: `ChatMemberMember.tag`, `ChatMemberRestricted.tag`, `Message.sender_tag`
- **`setChatMemberTag`**, `can_edit_tag`, `can_manage_tags` (admin)

---

## 9.6 (2026-03-01)

### Managed Bots (SaaS uchun muhim)
| API | Vazifa |
|-----|--------|
| `User.can_manage_bots` | Manager bot belgisi |
| `KeyboardButtonRequestManagedBot` | Tugma orqali managed bot so'rov |
| `ManagedBotCreated`, `ManagedBotUpdated` | Update/message |
| **`getManagedBotToken`**, **`replaceManagedBotToken`** | Token boshqaruv |
| `savePreparedKeyboardButton` | Mini App → keyboard |
| WebApp **`requestChat`** | Mini App chat tanlash |
| Link | `https://t.me/newbot/{manager}/{suggested}[?name=]` |

### Polls / Quizzes (katta yangilanish)
- Quiz: **multiple correct** (`correct_option_ids`)
- `allows_revoting`, `shuffle_options`, `allow_adding_options`, `hide_results_until_closes`
- Poll **description** + entities
- `PollOption.persistent_id`, `PollAnswer.option_persistent_ids`
- Dynamic options: `added_by_user`, `added_by_chat`, `addition_date`
- `PollOptionAdded`, `PollOptionDeleted` service messages
- Reply to poll option: `ReplyParameters.poll_option_id`, `Message.reply_to_poll_option_id`
- Max auto-close: **2628000** s
- `date_time` entity checklist/gift/sendGift kontekstlarida

---

## 10.0 (2026-04-03)

### Guest Mode
- Bot guruh a'zosi bo'lmasdan ba'zi xabarlarni qabul qiladi
- `User.supports_guest_queries`
- `Message.guest_bot_caller_*`, `guest_query_id`
- Update: **`guest_message`**
- **`answerGuestQuery`**, `SentGuestMessage`

### Chat management
- `can_react_to_messages` (permissions)
- `getChatAdministrators(return_bots=True)`
- **`deleteAllMessageReactions`**, **`deleteMessageReaction`**
- Guruhda boshqa bot xabarlarini ko'rish

### Polls + media
- Poll option/media: `InputMediaSticker`, `InputMediaLocation`, `InputMediaVenue`, `InputMediaLink` (10.1)
- `PollMedia`, poll/quiz **media** option va explanation'da
- `members_only`, `country_codes` poll filter
- Min options: **1** (oldin 2)

### Live photos
- `LivePhoto`, `InputMediaLivePhoto`, **`sendLivePhoto`**
- Paid: `PaidMediaLivePhoto`, `InputPaidMediaLivePhoto`
- sendMediaGroup, editMessageMedia

### General
- **Business bots — Premium shart emas**
- **Bot-to-bot** xabar (ikkala tomonda yoqilgan bo'lsa)
- `sendMessageDraft` bo'sh matn
- **`getManagedBotAccessSettings`**, **`setManagedBotAccessSettings`**
- **`getUserPersonalChatMessages`**

---

## 10.1 (2026-06-11) — tgplatform RichText uchun asosiy

### Rich Messages (Bot API native RichText)
**Yuborish:**
- **`sendRichMessage`**, **`sendRichMessageDraft`** (streaming)
- **`editMessageText`** + `rich_message` parametri
- `InputRichMessage`, `InputRichMessageContent` (inline/guest/WebApp)

**Model:**
- `RichMessage`, `Message.rich_message`
- `RichText` + 20+ `RichText*` inline turlar
- `RichBlock*` — paragraph, heading, table, list, collage, slideshow, map, media blocks, **`RichBlockThinking`** (AI streaming), va hokazo

**Semantika:** Eski `entities` + HTML o'rniga **strukturali bloklar**. AI javoblarni `sendRichMessageDraft` bilan stream qilish — Telegram tomonidan rasmiy yo'l.

### Join Request Queries
- `User.supports_join_request_queries`, `ChatFullInfo.guard_bot`
- `ChatJoinRequest.query_id`
- **`answerChatJoinRequestQuery`**, **`sendChatJoinRequestWebApp`**

### Polls
- `PollMedia.link`, `InputMediaLink`

---

## Domain xaritasi (9.1+)

```text
Content/RichText ████████████ 10.1 (asosiy)
AI Streaming     ██████████   9.3 sendMessageDraft → 10.1 sendRichMessageDraft
Business         █████████    9.1 checklists, 10.0 no-Premium, guest
Billing/Stars    ████████     9.1 getMyStarBalance, 9.3 paid media 25k
Multi-tenant     ████████     9.6 managed bots
Moderation/DM    ██████       9.2 suggested posts, channel DM topics
Polls            ██████       9.6, 10.0 media polls
Gifts            ████         9.1–9.3 (marketplace ixtiyoriy)
Member tags      ███          9.5
Live media       ███          10.0 live photos
```

---

## tgplatform bilan bog'liqlik (qisqa)

| Yo'nalish | Hozir | Kerak (9.1+) |
|-----------|-------|----------------|
| Post/RichText | `body_text` + `entities` HTML | **10.1** `InputRichMessage` + draft stream |
| AI chat | Claude text → sendMessage | **9.3/10.1** draft/stream API |
| Billing | `StarLedger` local | **9.1** `getMyStarBalance` sync |
| Business | `business.py` connection | **9.1** checklists, **10.0** expanded rights |
| SaaS bots | TenantBot per tenant | **9.6** managed bots pattern |
| Onboarding | `/post` FSM | Rich block composer UI |

Batafsil: [tgplatform-gap-analysis.md](./tgplatform-gap-analysis.md)

---

## Appendix A — Rich Messages (10.1) texnik reference

### sendRichMessage parametrlari
| Parametr | Majburiy | Izoh |
|----------|----------|------|
| `chat_id` | Ha | Target chat / `@username` |
| `rich_message` | Ha | `InputRichMessage` |
| `business_connection_id` | Yo'q | Business nomidan yuborish |
| `message_thread_id` | Yo'q | Forum / private topic |
| `direct_messages_topic_id` | Yo'q | Channel DM topic |
| `disable_notification`, `protect_content` | Yo'q | Standart |
| `allow_paid_broadcast` | Yo'q | 1000 msg/s, 0.1 Star/msg |
| `message_effect_id` | Yo'q | Private chat effektlar |
| `suggested_post_parameters` | Yo'q | Channel DM suggested post |
| `reply_parameters`, `reply_markup` | Yo'q | Reply + keyboard |

### sendRichMessageDraft (streaming)
- Faqat **private chat**
- `draft_id` — non-zero, bir xil ID animatsiya bilan yangilanadi
- **30 soniya** ephemeral preview; yakunida **`sendRichMessage`** chaqirish shart
- AI (`RichBlockThinking`) streaming uchun mo'ljallangan

### RichBlock turlari (type field)
| type | HTML analog | Izoh |
|------|-------------|------|
| `paragraph` | `<p>` | Oddiy matn |
| `heading` | `<h1>`–`<h6>` | `size` 1–6 |
| `pre` | `<pre><code>` | `language` ixtiyoriy |
| `footer` | `<footer>` | |
| `divider` | `<hr>` | |
| `math` | — | Matematik ifoda |
| `anchor` | — | Ichki havola |
| `list` | `<ul>`/`<ol>` | `RichBlockListItem` |
| `blockquote` | `<blockquote>` | |
| `pullquote` | — | |
| `collage` | — | Media grid |
| `slideshow` | — | Media carousel |
| `table` | `<table>` | `RichBlockTableCell` |
| `details` | `<details>` | Spoiler blok |
| `map` | — | Xarita |
| `animation`, `audio`, `photo`, `video`, `voice` | media | Media bloklar |
| `thinking` | — | **AI streaming** placeholder |

### RichText inline turlari
`bold`, `italic`, `underline`, `strikethrough`, `spoiler`, `date_time`, `text_mention`, `subscript`, `superscript`, `marked`, `code`, `custom_emoji`, `math`, `url`, `email`, `phone`, `bank_card`, `mention`, `hashtag`, `cashtag`, `bot_command`, `anchor`, `reference`, `reference_link`

To'liq schema: `docs/markdown/bots-api.md` — `InputRichMessage`, `RichBlock*` bo'limlari.

