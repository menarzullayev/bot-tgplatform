---
version: 5.5
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 5.5**

* Bots are now allowed to contact users who sent a join request to a chat where the bot is an administrator with the _can_invite_users_ administrator right - even if the user never interacted with the bot before.

* Added support for mentioning users by their ID in inline keyboards. This will only work in Telegram versions released after December 7, 2021. Older clients will display _unsupported message_.

* Added the methods banChatSenderChat and unbanChatSenderChat for banning and unbanning channel chats in supergroups and channels.

* Added the field _has_private_forwards_ to the class Chat for private chats, which can be used to check the possibility of mentioning the user by their ID.

* Added the field _has_protected_content_ to the classes Chat and Message.

* Added the field _is_automatic_forward_ to the class Message.

**Note:** After this update it will become impossible to forward messages from some chats. Use the fields _has_protected_content_ in the classes Message and Chat to check this.

**Note:** After this update users are able to send messages on behalf of channels they own. Bots are expected to use the field _sender_chat_ in the class Message to correctly support such messages.

**Note:** As previously announced, user identifiers can now have up to 52 significant bits and require a 64-bit integer or double-precision float type to be stored safely.

#### __November 5, 2021
