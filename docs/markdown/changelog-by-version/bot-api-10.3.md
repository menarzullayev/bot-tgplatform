---
version: 10.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 10.3**

**Rich Messages**

* Added the class RichMessageButton representing a button in a RichMessage.

* Added the class RichTextButton.

* Added the classes RichBlockButtons and InputRichBlockButtons.

* Added the field _is_compact_ to the classes RichBlockTable and InputRichBlockTable.

* Added the classes RichBlockExpandableBlockQuotation and InputRichBlockExpandableBlockQuotation representing a block quotation, which can be expanded or collapsed back.

* Added the classes RichBlockDocument and InputRichBlockDocument, containing a file.

* Added support for links of the form `tg://document?id=` for general file uploads in rich messages.

**Ephemeral messages**

* Added the class EphemeralMessageParameters and replaced the parameters _receiver_user_id_ and _callback_query_id_ in the methods sendMessage, sendAnimation, sendAudio, sendDocument, sendLivePhoto, sendPhoto, sendSticker, sendVideo, sendVideoNote, sendVoice, sendContact, sendLocation and sendVenue with the parameter _ephemeral_message_parameters_.

* Added the parameter _ephemeral_message_parameters_ to the method sendRichMessage.

* Added the field _replace_callback_query_message_ to the class EphemeralMessageParameters, which allows bots to show an ephemeral message in place of the original message.

* Supported upload of new files in editEphemeralMessageMedia.

* Added the parameter _show_caption_above_media_ to the method editEphemeralMessageCaption.

* Added the parameter _rich_message_ to the method editEphemeralMessageText.

* Added the field _can_send_welcome_messages_ to the classes ChatAdministratorRights and ChatMemberAdministrator.

* Added the parameter _can_send_welcome_messages_ to the method promoteChatMember.

**Reply markup**

* Added the class DisabledButton and the field _disabled_ to the class InlineKeyboardButton.

* Added the field _force_reply_ to the classes InlineKeyboardMarkup and ReplyKeyboardMarkup.

**General**

* Added the parameters _can_stop_ and _keep_on_stop_ to the methods sendMessageDraft and sendRichMessageDraft.

* Added updates about user stopping message generation, represented by the class MessageGenerationStopped and the field _stopped_message_generation_ in the class Update.

* Added the class CommunityChatJoined and the field _community_chat_joined_ to the class Message for service messages about join of a chat from a community.

* Added the fields _text_, _entities_ and _is_private_ to the class UniqueGiftInfo.

#### __July 14, 2026
