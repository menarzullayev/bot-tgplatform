---
version: 5.1
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 5.1**

**Added two new update types**

* Added updates about member status changes in chats, represented by the class ChatMemberUpdated and the fields _my_chat_member_ and _chat_member_ in the Update class. The bot must be an administrator in the chat to receive _chat_member_ updates about other chat members. By default, only _my_chat_member_ updates about the bot itself are received.

**Improved Invite Links**

* Added the class ChatInviteLink, representing an invite link to a chat.

* Added the method createChatInviteLink, which can be used to create new invite links in addition to the primary invite link.

* Added the method editChatInviteLink, which can be used to edit non-primary invite links created by the bot.

* Added the method revokeChatInviteLink, which can be used to revoke invite links created by the bot.

**Voice Chat Info**

* Added the type VoiceChatStarted and the field _voice_chat_started_ to the class Message.

* Added the type VoiceChatEnded and the field _voice_chat_ended_ to the class Message.

* Added the type VoiceChatParticipantsInvited and the field _voice_chat_participants_invited_ to the class Message.

* Added the new administrator privilege _can_manage_voice_chats_ to the class ChatMember and parameter _can_manage_voice_chats_ to the method promoteChatMember. For now, bots can use this privilege only for passing to other administrators.

**And More**

* Added the type MessageAutoDeleteTimerChanged and the field _message_auto_delete_timer_changed_ to the class Message.

* Added the parameter _revoke_messages_ to the method kickChatMember, allowing to delete all messages from a group for the user who is being removed.

* Added the new administrator privilege _can_manage_chat_ to the class ChatMember and parameter _can_manage_chat_ to the method promoteChatMember. This administrator right is implied by any other administrator privilege.

* Supported the new _bowling_ animation for the random dice. Choose between different animations (dice, darts, basketball, football, bowling, slot machine) by specifying the _emoji_ parameter in the method sendDice.

---

>

** WARNING! **
After one of the upcoming Bot API updates, some user identifiers will become bigger than `2^31 - 1` and it will be no longer possible to store them in a signed 32-bit integer type. User identifiers will have up to 52 significant bits, so a 64-bit integer or double-precision float type would still be safe for storing them. Please make sure that your code can correctly handle such user identifiers.

---

### __2020

#### __November 4, 2020

Introducing **Bot API 5.0**

**Run Your Own Bot API Server**

* Bot API source code is now available at telegram-bot-api. You can now run your **own Bot API server** locally, boosting your bots' performance.

* Added the method logOut, which can be used to log out from the cloud Bot API server before launching your bot locally. You **must** log out the bot before running it locally, otherwise there is no guarantee that the bot will receive all updates.

* Added the method close, which can be used to close the bot instance before moving it from one local server to another.

**Transfer Bot Ownership**

* You can now use @BotFather to transfer your existing bots to another Telegram account.

**Webhooks**

* Added the parameter _ip_address_ to the method setWebhook, allowing to bypass DNS resolving and use the specified fixed IP address to send webhook requests.

* Added the field _ip_address_ to the class WebhookInfo, containing the current IP address used for webhook connections creation.

* Added the ability to drop all pending updates when changing webhook URL using the parameter _drop_pending_updates_ in the methods setWebhook and deleteWebhook.

**Working with Groups**

* The getChat request now returns the user's bio for private chats if available.

* The getChat request now returns the identifier of the linked chat for supergroups and channels, i.e. the discussion group identifier for a channel and vice versa.

* The getChat request now returns the location to which the supergroup is connected (see Local Groups). Added the class ChatLocation to represent the location.

* Added the parameter _only_if_banned_ to the method unbanChatMember to allow safe unban.

**Working with Files**

* Added the field _file_name_ to the classes Audio and Video, containing the name of the original file.

* Added the ability to disable server-side file content type detection using the parameter _disable_content_type_detection_ in the method sendDocument and the class inputMediaDocument.

**Multiple Pinned Messages**

* Added the ability to **pin messages in private chats**.

* Added the parameter _message_id_ to the method unpinChatMessage to allow unpinning of the specific pinned message.

* Added the method unpinAllChatMessages, which can be used to unpin all pinned messages in a chat.

**File Albums**

* Added support for sending and receiving audio and document albums in the method sendMediaGroup.

**Live Locations**

* Added the field _live_period_ to the class Location, representing a maximum period for which the live location can be updated.

* Added support for live location heading: added the field _heading_ to the classes Location, InlineQueryResultLocation, InputLocationMessageContent and the parameter _heading_ to the methods sendLocation and editMessageLiveLocation.

* Added support for proximity alerts in live locations: added the field _proximity_alert_radius_ to the classes Location, InlineQueryResultLocation, InputLocationMessageContent and the parameter _proximity_alert_radius_ to the methods sendLocation and editMessageLiveLocation.

* Added the type ProximityAlertTriggered and the field _proximity_alert_triggered_ to the class Message.

* Added possibility to specify the horizontal accuracy of a location. Added the field _horizontal_accuracy_ to the classes Location, InlineQueryResultLocation, InputLocationMessageContent and the parameter _horizontal_accuracy_ to the methods sendLocation and editMessageLiveLocation.

**Anonymous Admins**

* Added the field _sender_chat_ to the class Message, containing the sender of a message which is a chat (group or channel). For backward compatibility in non-channel chats, the field _from_ in such messages will contain the user 777000 for messages automatically forwarded to the discussion group and the user 1087968824 (@GroupAnonymousBot) for messages from anonymous group administrators.

* Added the field _is_anonymous_ to the class chatMember, which can be used to distinguish anonymous chat administrators.

* Added the parameter _is_anonymous_ to the method promoteChatMember, which allows to promote anonymous chat administrators. The bot itself should have the _is_anonymous_ right to do this. Despite the fact that bots can have the _is_anonymous_ right, they will never appear as anonymous in the chat. Bots can use the right only for passing to other administrators.

* Added the custom title of an anonymous message sender to the class Message as _author_signature_.

**And More**

* Added the method copyMessage, which sends a copy of any message.

* Maximum poll question length increased to 300.

* Added the ability to manually specify text entities instead of specifying the _parse_mode_ in the classes InputMediaPhoto, InputMediaVideo, InputMediaAnimation, InputMediaAudio, InputMediaDocument, InlineQueryResultPhoto, InlineQueryResultGif, InlineQueryResultMpeg4Gif, InlineQueryResultVideo, InlineQueryResultAudio, InlineQueryResultVoice, InlineQueryResultDocument, InlineQueryResultCachedPhoto, InlineQueryResultCachedGif, InlineQueryResultCachedMpeg4Gif, InlineQueryResultCachedVideo, InlineQueryResultCachedAudio, InlineQueryResultCachedVoice, InlineQueryResultCachedDocument, InputTextMessageContent and the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendVoice, sendPoll, editMessageText, editMessageCaption.

* Added the fields _google_place_id_ and _google_place_type_ to the classes Venue, InlineQueryResultVenue, InputVenueMessageContent and the optional parameters _google_place_id_ and _google_place_type_ to the method sendVenue to support Google Places as a venue API provider.

* Added the field _allow_sending_without_reply_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, sendMediaGroup to allow sending messages not a as reply if the replied-to message has already been deleted.

**And Last but not Least**

* Supported the new **football** and **slot machine** animations for the random dice. Choose between different animations (dice, darts, basketball, football, slot machine) by specifying the _emoji_ parameter in the method sendDice.

#### __June 4, 2020
