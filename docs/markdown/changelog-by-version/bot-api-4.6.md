---
version: 4.6
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.6**

* Supported Polls 2.0.

* Added the ability to send non-anonymous, multiple answer, and quiz-style polls: added the parameters _is_anonymous_, _type_, _allows_multiple_answers_, _correct_option_id_, _is_closed_ options to the method sendPoll.

* Added the object KeyboardButtonPollType and the field _request_poll_ to the object KeyboardButton.

* Added updates about changes of user answers in non-anonymous polls, represented by the object PollAnswer and the field _poll_answer_ in the Update object.

* Added the fields _total_voter_count_, _is_anonymous_, _type_, _allows_multiple_answers_, _correct_option_id_ to the Poll object.

* Bots can now send polls to private chats.

* Added more information about the bot in response to the getMe request: added the fields _can_join_groups_, _can_read_all_group_messages_ and _supports_inline_queries_ to the User object.

* Added the optional field _language_ to the MessageEntity object.

### __2019

#### __December 31, 2019
