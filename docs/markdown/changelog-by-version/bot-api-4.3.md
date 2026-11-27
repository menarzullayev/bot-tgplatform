---
version: 4.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.3**

* Added support for **Seamless Telegram Login** on external websites.

* Added the new object LoginUrl and the new field _login_url_ to the InlineKeyboardButton object which allows to **automatically authorize** users before they go to a URL specified by the bot. Users will be asked to confirm authorization in their Telegram app (needs version 5.7 or higher) when they press the button:

**Also in this update:**

* Added the field `reply_markup` to the Message object, containing the inline keyboard attached to the message.

* If a message with an inline keyboard is forwarded, the forwarded message will now have an inline keyboard if the keyboard contained only _url_ and _login_url_ buttons or if the message was sent via a bot and the keyboard contained only _url_, _login_url_, _switch_inline_query_ or _switch_inline_query_current_chat_ buttons. In the latter case, _switch_inline_query_current_chat_ buttons are replaced with _switch_inline_query_ buttons.

* Bots now receive the _edited_message_ Update even if only _Message.reply_markup_ has changed.

* Bots that have the _can_edit_messages_ right in a channel can now use the method editMessageReplyMarkup for messages written by other administrators forever without the 48 hours limit.

* Don't forget that starting in **July 2019**, **webhook requests** from Bot API will be coming from the subnets `149.154.160.0/20` and `91.108.4.0/22`. Most users won't need to do anything to continue receiving webhooks. If you control inbound access with a firewall, you may need to update your configuration. You can always find the list of actual IP addresses of servers used to send webhooks there: https://core.telegram.org/bots/webhooks.

#### __April 14, 2019
