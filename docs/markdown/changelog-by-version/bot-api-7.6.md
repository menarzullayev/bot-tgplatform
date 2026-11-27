---
version: 7.6
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.6**

* Added the classes PaidMedia, PaidMediaInfo, PaidMediaPreview, PaidMediaPhoto and PaidMediaVideo, containing information about paid media.

* Added the method sendPaidMedia and the classes InputPaidMedia, InputPaidMediaPhoto and InputPaidMediaVideo, to support sending paid media.

* Documented that the methods copyMessage and copyMessages cannot be used to copy paid media.

* Added the field _can_send_paid_media_ to the class ChatFullInfo.

* Added the field _paid_media_ to the classes Message and ExternalReplyInfo.

* Added the class TransactionPartnerTelegramAds, containing information about Telegram Star transactions involving the Telegram Ads Platform.

* Added the field _invoice_payload_ to the class TransactionPartnerUser, containing the bot-specified invoice payload.

* Changed the default opening mode for Direct Link Mini Apps.

* Added support for launching Web Apps via `t.me` link in the class MenuButtonWebApp.

* Added the field _section_separator_color_ to the class ThemeParams.

#### __June 18, 2024
