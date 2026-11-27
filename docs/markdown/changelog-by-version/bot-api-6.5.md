---
version: 6.5
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.5**

* Added requests for users and chats and support for granular media permissions.

* Added the class KeyboardButtonRequestUser and the field _request_user_ to the class KeyboardButton.

* Added the class KeyboardButtonRequestChat and the field _request_chat_ to the class KeyboardButton.

* Added the classes UserShared, ChatShared and the fields _user_shared_, and _chat_shared_ to the class Message.

* Replaced the fields _can_send_media_messages_ in the classes ChatMemberRestricted and ChatPermissions with separate fields _can_send_audios_, _can_send_documents_, _can_send_photos_, _can_send_videos_, _can_send_video_notes_, and _can_send_voice_notes_ for different media types.

* Added the parameter _use_independent_chat_permissions_ to the methods restrictChatMember and setChatPermissions.

* Added the field _user_chat_id_ to the class ChatJoinRequest.

### __2022

#### __December 30, 2022
