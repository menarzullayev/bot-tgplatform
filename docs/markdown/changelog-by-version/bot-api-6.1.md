---
version: 6.1
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.1**

**Media in Descriptions**

* Added support for photos and videos in the 'What can this bot do?' section (shown on the bot's start screen). Use BotFather to set up media.

**Web App Improvements**

* Added the fields _version_, _headerColor_, _backgroundColor_, _BackButton_, _HapticFeedback_ and the methods _isVersionAtLeast_, _setHeaderColor_, _setBackgroundColor_, _openLink_, _openTelegramLink_, _openInvoice_ to the class WebApp.

* Added the field _secondary_bg_color_ to the class ThemeParams.

* Added the method _offClick_ to the class MainButton.

* Added the fields _chat_, _can_send_after_ to the class WebAppInitData.

* Added the events _backButtonClicked_, _settingsButtonClicked_, _invoiceClosed_.

**Join Requests & Payments**

* Added the fields _join_to_send_messages_ and _join_by_request_ to the class Chat.

* Added the ability to process join requests which were created without an invite link. Bots will receive a “chat_join_request” update as usual.

* Added the method createInvoiceLink to generate an HTTP link for an invoice.

**Telegram Premium Support** (more info)

* The maximum value of the field _file_size_ in the classes Animation, Audio, Document, Video, Voice, and File can no longer be stored in a signed 32-bit integer type. This change is necessary to support 4GB files uploaded by premium accounts.

* Added the field _is_premium_ to the class User.

* Added the field _premium_animation_ to the class Sticker.

**Attachment Menu Integration**

* Added the field _added_to_attachment_menu_ to the class User.

* Bots integrated in the attachment menu can now be used in groups, supergroups and channels.

* Added support for t.me links that can be used to select the chat in which the attachment menu with the bot will be opened.

**Other Changes**

* Added the parameter _secret_token_ to the method setWebhook.

* As previously announced, only HTTPS links are now allowed in _login_url_ inline keyboard buttons.

#### __April 16, 2022
