---
version: 10.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 10.2**

**Rich Messages**

* Added the class InputRichMessageMedia and the field _media_ to the class InputRichMessage, allowing bots to explicitly specify media used in _markdown_ or _html_ formatting when sending a rich message.

* Added the class InputMediaVoiceNote, representing a voice message to be sent.

* Added the class InputRichBlockListItem, which represents an item in a list to be sent.

* Added the classes InputRichBlockParagraph, InputRichBlockSectionHeading, InputRichBlockPreformatted, InputRichBlockFooter, InputRichBlockDivider, InputRichBlockMathematicalExpression, InputRichBlockAnchor, InputRichBlockList, InputRichBlockBlockQuotation, InputRichBlockPullQuotation, InputRichBlockCollage, InputRichBlockSlideshow, InputRichBlockTable, InputRichBlockDetails, InputRichBlockMap, InputRichBlockAnimation, InputRichBlockAudio, InputRichBlockPhoto, InputRichBlockVideo, InputRichBlockVoiceNote and InputRichBlockThinking, which represent different types of blocks available to format an outgoing rich message.

* Added the field _blocks_ to the class InputRichMessage, allowing bots to specify rich message formatting via block entities.

**Ephemeral Messages**

* Introduced support for Ephemeral Messages, allowing bots to send group messages and receive commands that are visible only to a specific user and the bot.

* Added the field _is_ephemeral_ to the class BotCommand.

* Added the field _receiver_user_ to the class Message.

* Added the field _ephemeral_message_id_ to the class Message.

* Added the parameters _receiver_user_id_ and _callback_query_id_ to the methods sendMessage, sendAnimation, sendAudio, sendDocument, sendLivePhoto, sendPhoto, sendSticker, sendVideo, sendVideoNote, sendVoice, sendContact, sendLocation, sendVenue.

* Added the field _ephemeral_message_id_ to the class ReplyParameters, allowing bots to reply to ephemeral messages.

* Marked the field _message_id_ in the class ReplyParameters as optional if the field _ephemeral_message_id_ is present.

* Added the methods editEphemeralMessageText, editEphemeralMessageMedia, editEphemeralMessageCaption, and  editEphemeralMessageReplyMarkup allowing bots to edit ephemeral messages.

* Added the method deleteEphemeralMessage allowing bots to delete ephemeral messages.

**Communities**

* Introduced initial support for **Communities** - several supergroups, channels, and bots linked together around a shared topic or audience.

* Added the class Community which represents a community.

* Added the class CommunityChatAdded and the field _community_chat_added_ to the class Message.

* Added the class CommunityChatRemoved and the field _community_chat_removed_ to the class Message.

* Added the field _community_ to the class ChatFullInfo.

**General**

* Added updates about changes to a user payment subscription, represented by the class BotSubscriptionUpdated and the field _subscription_ in the class Update.

* Hardened the security of Mini Apps by disallowing the usage of Mini App methods from origins different from the original Mini App domain. The protection will be automatically enabled for all Mini Apps on July 20, 2026. You can opt-out from the protection through the @BotFather Mini App. If you do so, you acknowledge that it is the responsibility of the bot to ensure that the Mini App has no links to untrusted sites.

#### __June 11, 2026
