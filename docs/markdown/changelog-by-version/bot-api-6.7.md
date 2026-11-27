---
version: 6.7
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.7**

* Added support for launching Web Apps from inline query results by replacing the parameters _switch_pm_text_ and _switch_pm_parameter_ of the method answerInlineQuery with the parameter _button_ of type InlineQueryResultsButton.

* Added the field _web_app_name_ to the class WriteAccessAllowed.

* Added the field _switch_inline_query_chosen_chat_ of the type SwitchInlineQueryChosenChat to the class InlineKeyboardButton, which allows bots to switch to inline mode in a chosen chat of the given type.

* Added the field _via_chat_folder_invite_link_ to the class ChatMemberUpdated.

* Added the ability to set different bot names for different user languages using the method setMyName.

* Added the ability to get the current bot name in the given language as the class BotName using the method getMyName.

* Added the ability to change bot settings from the bot's profile in official Telegram apps, including the ability to set animated profile photos.

* Added the ability to specify custom emoji entities using HTML and MarkdownV2 formatting options for bots that purchased additional usernames on Fragment.

#### __March 9, 2023
