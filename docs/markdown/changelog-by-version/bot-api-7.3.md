---
version: 7.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.3**

* Added support for InlineKeyboardMarkup with _url_, _login_url_, and _callback_game_ buttons for messages sent on behalf of a business account.

* Added the field _via_join_request_ to the class ChatMemberUpdated.

* Added support for live locations that can be edited indefinitely, allowing 0x7FFFFFFF to be used as _live_period_.

* Added the parameter _live_period_ to the method editMessageLiveLocation.

* Added the field _question_entities_ to the class Poll.

* Added the field _text_entities_ to the class PollOption.

* Added the parameters _question_parse_mode_ and _question_entities_ to the method sendPoll.

* Added the class InputPollOption and changed the type of the parameter _options_ in the method sendPoll to Array of InputPollOption.

* Added the classes ChatBackground, BackgroundType, BackgroundFill and the field _chat_background_set_ of type ChatBackground to the class Message, describing service messages about background changes.

* Split out the class ChatFullInfo from the class Chat and changed the return type of the method getChat to ChatFullInfo.

* Added the field _max_reaction_count_ to the class ChatFullInfo.

* Documented that .MP3 and .M4A files can be used as voice messages.

#### __March 31, 2024
