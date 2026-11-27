---
version: 4.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.2**

* Added support for native polls: added the object Poll, the methods sendPoll and stopPoll and the field _poll_ in the Message and Update objects.

* The method deleteMessage can now be used to delete messages sent by a user to the bot in private chats within 48 hours.

* Added support for pinned messages in basic groups in addition to supergroups and channel chats: you can pass group's chat_id to pinChatMessage and unpinChatMessage, and receive the pinned group message in Chat object.

* Added the field _is_member_ to the ChatMember object, which can be used to find whether a restricted user is a member of the chat.

* Added the field _forward_sender_name_ to the Message object, containing name of the sender who has opted to hide their account.

* Starting in July 2019, webhook requests from Bot API will be coming from the subnets `149.154.160.0/20` and `91.108.4.0/22`. Most users won't need to do anything to continue receiving webhooks. If you control inbound access with a firewall, you may need to update your configuration. You can always find the list of actual IP addresses of servers used to send webhooks there: https://core.telegram.org/bots/webhooks.

* Document thumbnails now should be inscribed in a 320x320 square instead of 90x90.

### __2018

#### __August 27, 2018
