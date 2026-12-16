---
version: 10.5
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 10.5**

**Bot Settings**

* Added the method setMySettings, allowing bots to change their settings, including inline mode settings, privacy mode, the ability to be added to groups, forum topic mode in private chats, and the mode of receiving callback queries.

* Added the ability to receive callback queries from buttons in messages sent by the bot with the field _inline_message_id_ instead of the field _message_ in the class CallbackQuery, depending on the parameter _callback_query_mode_ of the method setMySettings.

* Added the ability for bots to show the list of topics in a sidebar in private chats with the bot using the parameter _has_topic_sidebar_ of the method setMySettings.

* Split out the class BotFullInfo from the class User and changed the return type of the method getMe to _BotFullInfo_. The fields that were returned only in getMe were removed from the class User.

* Added the field _active_usernames_ to the class BotFullInfo, allowing the bot to get the list of all its active usernames.

* Added the field _inline_query_placeholder_ to the class BotFullInfo, allowing the bot to get its placeholder for inline queries.

* Added the field _needs_inline_query_location_ to the class BotFullInfo, allowing the bot to check whether it requests the location of the user with every inline query.

* Added the field _has_topic_sidebar_ to the class BotFullInfo, allowing the bot to check whether topics in private chats with the bot are shown in a sidebar.

**General**

* Added the ability for bot owners to invite up to 10 users at once to private chats with the bot by pressing the link `https://t.me/botinvite/<bot_username>`. The bot can send messages to the invited users.

* Added the field _inviter_ to the class WriteAccessAllowed for service messages about users invited to the private chat with the bot by the owner of the bot.

* Replaced the field _text_ with the field _blocks_ in the classes RichBlockExpandableBlockQuotation and InputRichBlockExpandableBlockQuotation, allowing expandable block quotations to contain arbitrary blocks.

#### __November 9, 2026
