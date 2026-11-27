---
version: 5.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 5.4**

* Added the the parameter `creates_join_request` to the methods createChatInviteLink and editChatInviteLink for managing chat invite links that create join requests (read more about this on our blog).

* Added the fields `creates_join_request` and `pending_join_request_count` to the class ChatInviteLink.

* Added the field `name` to the class ChatInviteLink and the parameters `name` to the methods createChatInviteLink and editChatInviteLink for managing invite link names.

* Added updates about new requests to join the chat, represented by the class ChatJoinRequest and the field _chat_join_request_ in the Update class. The bot must be an administrator in the chat with the _can_invite_users_ administrator right to receive these updates.

* Added the methods approveChatJoinRequest and declineChatJoinRequest for managing requests to join the chat.

* Added support for the _choose_sticker_ action in the method sendChatAction.

---

>

** WARNING! **
User identifiers will become bigger than `2^31 - 1` before the end of this year and it will be no longer possible to store them in a signed 32-bit integer type. User identifiers will have up to 52 significant bits, so a 64-bit integer or double-precision float type would still be safe for storing them. Please make sure that your code can correctly handle such user identifiers.

---

#### __June 25, 2021
