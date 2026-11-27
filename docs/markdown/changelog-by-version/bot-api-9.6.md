---
version: 9.6
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 9.6**

**Managed Bots**

* Added the field _can_manage_bots_ to the class User.

* Added the class KeyboardButtonRequestManagedBot and the field _request_managed_bot_ to the class KeyboardButton.

* Added the class ManagedBotCreated and the field _managed_bot_created_ to the class Message.

* Added updates about the creation of managed bots and the change of their token, represented by the class ManagedBotUpdated and the field _managed_bot_ in the class Update.

* Added the methods getManagedBotToken and replaceManagedBotToken.

* Added the class PreparedKeyboardButton and the method savePreparedKeyboardButton, allowing bots to request users, chats and managed bots from Mini Apps.

* Added the method _requestChat_ to the class WebApp.

* Added support for `https://t.me/newbot/{manager_bot_username}/{suggested_bot_username}[?name={suggested_bot_name}]` links, allowing bots to request the creation of a managed bot via a link.

**Polls**

* Added support for quizzes with multiple correct answers.

* Replaced the field _correct_option_id_ with the field _correct_option_ids_ in the class Poll.

* Replaced the parameter _correct_option_id_ with the parameter _correct_option_ids_ in the method sendPoll.

* Allowed to pass _allows_multiple_answers_ for quizzes in the method sendPoll.

* Increased the maximum time for automatic poll closure to 2628000 seconds.

* Added the field _allows_revoting_ to the class Poll.

* Added the parameter _allows_revoting_ to the method sendPoll.

* Added the parameter _shuffle_options_ to the method sendPoll.

* Added the parameter _allow_adding_options_ to the method sendPoll.

* Added the parameter _hide_results_until_closes_ to the method sendPoll.

* Added the fields _description_ and _description_entities_ to the class Poll.

* Added the parameters _description_, _description_parse_mode_, and _description_entities_ to the method sendPoll.

* Added the field _persistent_id_ to the class PollOption, representing a persistent identifier for the option.

* Added the field _option_persistent_ids_ to the class PollAnswer.

* Added the fields _added_by_user_ and _added_by_chat_ to the class PollOption, denoting the user and the chat which added the option.

* Added the field _addition_date_ to the class PollOption, describing the date when the option was added.

* Added the class PollOptionAdded and the field _poll_option_added_ to the class Message.

* Added the class PollOptionDeleted and the field _poll_option_deleted_ to the class Message.

* Added the field _poll_option_id_ to the class ReplyParameters, allowing bots to reply to a specific poll option.

* Added the field _reply_to_poll_option_id_ to the class Message.

* Allowed “date_time” entities in checklist title, checklist task text, TextQuote, ReplyParameters quote, sendGift, and giftPremiumSubscription.

#### __March 1, 2026
