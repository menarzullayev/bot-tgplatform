---
version: 4.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.4**

* Added support for **animated stickers**. New field _is_animated_ in Sticker and StickerSet objects, animated stickers can now be used in sendSticker and InlineQueryResultCachedSticker.

* Added support for **default permissions** in groups. New object ChatPermissions, containing actions which a member can take in a chat. New field _permissions_ in the Chat object; new method setChatPermissions.

* The field _all_members_are_administrators_ has been removed from the documentation for the Chat object. The field is still returned in the object for backward compatibility, but new bots should use the _permissions_ field instead.

* Added support for more permissions for group and supergroup members: added the new field _can_send_polls_ to ChatMember object, added _can_change_info_, _can_invite_users_, _can_pin_messages_ in ChatMember object for restricted users (previously available only for administrators).

* The method restrictChatMember now takes the new user permissions in a single argument of the type ChatPermissions. The old way of passing parameters will keep working for a while for backward compatibility.

* Added _description_ support for basic groups (previously available in supergroups and channel chats). You can pass a group's chat_id to setChatDescription and receive the group's description in the Chat object in the response to getChat method.

* Added _invite_link_ support for basic groups (previously available in supergroups and channel chats). You can pass a group's chat_id to exportChatInviteLink and receive the group's invite link in the Chat object in the response to getChat method.

* File identifiers from the ChatPhoto object are now invalidated and can no longer be used whenever the photo is changed.

* All **webhook requests** from the Bot API are now coming from the subnets `149.154.160.0/20` and `91.108.4.0/22`. Most users won't need to do anything to continue receiving webhooks. If you control inbound access with a firewall, you may need to update your configuration. You can always find the list of actual IP addresses of servers used to send webhooks there: https://core.telegram.org/bots/webhooks.

* As of the **next Bot API** update (**version 4.5**), nested MessageEntity objects will be allowed in message texts and captions. Please make sure that your code can correctly handle such entities.

#### __May 31, 2019
