---
version: 3.1
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 3.1**. Build your own robotic police force for supergoups with these new methods for admin bots:

* Added new methods restrictChatMember and promoteChatMember to manage users and admins, added new parameter _until_date_ to kickChatMember for temporary bans.

* Added new methods exportChatInviteLink, setChatPhoto, deleteChatPhoto, setChatTitle, setChatDescription, pinChatMessage and unpinChatMessage to manage groups and channels.

* Added the new fields _photo_, _description_ and _invite_link_ to the Chat object.

* Added the new fields _until_date_, _can_be_edited_, _can_change_info_, _can_post_messages_, _can_edit_messages_, _can_delete_messages_, _can_invite_users_, _can_restrict_members_, _can_pin_messages_, _can_promote_members_, _can_send_messages_, _can_send_media_messages_, _can_send_other_messages_ and _can_add_web_page_previews_ to the ChatMember object.

#### __May 18, 2017

Introducing **Bot API 3.0**.

**NEW Payment Platform**

See Introduction to Bot Payments for a brief overview. If you're not a developer, you may like this user-friendly blog post better.

* Your bot can now accept payments for goods and services via Telegram.

* Added new kinds of updates, _shipping_query_ and _pre_checkout_query_, and new types of message content, _invoice_ and _successful_payment_.

* Added new methods for payments: sendInvoice, answerShippingQuery, and answerPreCheckoutQuery.

* Added a new type of button, the **pay** button to InlineKeyboardButton.

**NEW Video Messages**

* As of Telegram v.4.0, users can send short rounded video messages, using an interface similar to that of voice notes.

* Added the sendVideoNote method, the new field _video_note_ to Message, the fields _record_video_note_ or _upload_video_note_ to sendChatAction.

**NEW Multilingual Bots**

* The User object now may have a _language_code_ field that contains the IETF language tag of the user's language.

* Thanks to this, your bot can now offer localized responses to users that speak different languages.

**More power to admin bots**

* unbanChatMemeber now also works in channels!

* New method deleteMessage that allows the bot to delete its own messages, as well as messages posted by other in groups and channels where the bot is an administrator.

**Minor Changes**

* Replaced the field _new_chat_member_ in Message with _new_chat_members_ (the old field will still be available for a while for compatibility purposes).

* Inline keyboards with _switch_inline_query_ and _switch_inline_query_current_chat_ can no longer be sent to channels because they are useless there.

* New fields _gif_duration_ in InlineQueryResultGif and _mpeg4_duration_ in InlineQueryResultMpeg4Gif.

### __2016

#### __December 4, 2016

Introducing **Bot API 2.3.1**, a nifty little update that will give you more control over how your bot gets its updates.

* Use the new field _max_connections_ in setWebhook to optimize your bot's server load

* Use _allowed_updates_ in setWebhook and getUpdates to selectively subscribe to updates of a certain type. Among other things, this allows you to stop getting updates about new posts in channels where your bot is an admin.

* deleteWebhook moved out of setWebhook to get a whole separate method for itself.

#### __November 21, 2016
