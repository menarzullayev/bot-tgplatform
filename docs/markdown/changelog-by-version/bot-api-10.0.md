---
version: 10.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 10.0**

**Guest Mode**

* Introduced support for guest mode, allowing bots to receive certain messages and issue replies within chats they are not a member of.

* Added the field _supports_guest_queries_ to the class User.

* Added the fields _guest_bot_caller_user_ and _guest_bot_caller_chat_ to the class Message.

* Added the field _guest_query_id_ to the class Message.

* Added the field _guest_message_ to the class Update.

* Added the class SentGuestMessage and the method answerGuestQuery.

**Chat Management**

* Added the field _can_react_to_messages_ to the classes ChatMemberRestricted and ChatPermissions.

* Added the parameter _return_bots_ to the method getChatAdministrators.

* Added the method deleteAllMessageReactions.

* Added the method deleteMessageReaction.

* Added the ability to see certain messages sent by other bots in groups.

**Polls**

* Added the classes InputMediaSticker, InputMediaLocation, and InputMediaVenue.

* Added the class PollMedia, representing a media in a poll.

* Added the field _media_ to the class Poll, allowing bots to see media in polls.

* Added the field _explanation_media_ to the class Poll, allowing bots to see media in quiz explanations.

* Added the field _media_ to the class PollOption, allowing bots to see media in poll options.

* Added the class InputPollMedia and the parameters _media_ and _explanation_media_ to the method sendPoll, allowing bots to add media to polls.

* Added the class InputPollOptionMedia and the field _media_ to the class InputPollOption, allowing bots to add media to poll options.

* Added the field _members_only_ to the class Poll.

* Added the parameter _members_only_ to the method sendPoll.

* Added the field _country_codes_ to the class Poll.

* Added the parameter _country_codes_ to the method sendPoll.

* Decreased the minimum number of poll options from 2 to 1.

**Live photos**

* Added the class LivePhoto, which represents a photo with a short video.

* Added the class InputMediaLivePhoto.

* Added the field _live_photo_ to the classes Message and ExternalReplyInfo.

* Added the method sendLivePhoto, allowing bots to send live photos.

* Added the class PaidMediaLivePhoto, which describes a paid media with a live photo.

* Added the class InputPaidMediaLivePhoto, allowing bots to send live photos as paid media.

* Allowed to use live photos in sendMediaGroup and editMessageMedia,

**General**

* Allowed Business Bots to manage user accounts without a Telegram Premium subscription.

* Added the ability to send messages to other bots via username if both bots enabled bot-to-bot communication.

* Added the ability to reply to other bots from a business bot if the business bot enabled bot-to-bot communication.

* Allowed bots to pass an empty text in the method sendMessageDraft.

* Added the class BotAccessSettings and the method getManagedBotAccessSettings.

* Added the method setManagedBotAccessSettings.

* Added the method getUserPersonalChatMessages.

#### __April 3, 2026
