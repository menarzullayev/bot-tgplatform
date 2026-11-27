---
version: 7.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.2**

**Integration with Business Accounts**

* Added the class BusinessConnection and updates about the connection or disconnection of the bot to a business account, represented by the field _business_connection_ in the class Update.

* Added updates about new messages in a business account connected to the bot, represented by the field _business_message_ in the class Update.

* Added updates about message edits in a business account connected to the bot, represented by the field _edited_business_message_ in the class Update.

* Added updates about message deletion in a business account connected to the bot, represented by the class BusinessMessagesDeleted and the field _deleted_business_messages_ in the class Update.

* Added the method getBusinessConnection.

**Working on Behalf of Business Accounts**

* Added the parameter _business_connection_id_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendGame, and sendMediaGroup.

* Added the parameter _business_connection_id_ to the method sendChatAction.

* Added the field _business_connection_id_ to the class Message.

* Added the field _sender_business_bot_ to the class Message.

**Information about Business Accounts**

* Added the class BusinessIntro and the field _business_intro_ to the class Chat.

* Added the class BusinessLocation and the field _business_location_ to the class Chat.

* Added the classes BusinessOpeningHours and BusinessOpeningHoursInterval and the field _business_opening_hours_ to the class Chat.

**Mixed-Format Sticker Packs**

* Removed the fields _is_animated_ and _is_video_ from the class StickerSet.

* Added the field _format_ to the class InputSticker.

* Removed the parameter _sticker_format_ from the method createNewStickerSet.

* Added the parameter _format_ to the method setStickerSetThumbnail.

* Increased the maximum number of stickers in any regular and mask sticker set to 120.

* Allowed to upload .WEBM stickers using SendSticker.

**Request Chat Improvements**

* Added the fields _request_name_, _request_username_, and _request_photo_ to the class KeyboardButtonRequestUsers.

* Added the fields _request_title_, _request_username_, and _request_photo_ to the class KeyboardButtonRequestChat.

* Added the class _SharedUser_ and replaced the field _user_ids_ in the class UsersShared with the field _users_.

* Added the fields _title_, _username_, and _photo_ to the class ChatShared.

**Other Changes**

* Added the field _is_from_offline_ to the class Message.

* Added the field _can_connect_to_business_ to the class User.

* Added the field _personal_chat_ to the class Chat.

* Added the method replaceStickerInSet,

* Added the class Birthdate and the field _birthdate_ to the class Chat.

* Added the field _BiometricManager_ to the class WebApp.

#### __February 16, 2024
