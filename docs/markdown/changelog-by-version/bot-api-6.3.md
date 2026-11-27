---
version: 6.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.3**

* Added support for Topics in Groups.

* Added the field _is_forum_ to the class Chat.

* Added the fields _is_topic_message_ and _message_thread_id_ to the class Message to allow detection of messages belonging to a forum topic and their message thread identifier.

* Added the classes ForumTopicCreated, ForumTopicClosed, and ForumTopicReopened and the fields _forum_topic_created_, _forum_topic_closed_, and _forum_topic_reopened_ to the class Message. Note that service messages about forum topic creation can't be deleted with the deleteMessage method.

* Added the field _can_manage_topics_ to the classes ChatAdministratorRights, ChatPermissions, ChatMemberAdministrator, and ChatMemberRestricted.

* Added the parameter _can_manage_topics_ to the method promoteChatMember.

* Added the methods createForumTopic, editForumTopic, closeForumTopic, reopenForumTopic, deleteForumTopic, unpinAllForumTopicMessages, and getForumTopicIconStickers for forum topic management.

* Added the parameter _message_thread_id_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, sendMediaGroup, copyMessage, forwardMessage to support sending of messages to a forum topic.

* Added support for Multiple Usernames via the field _active_usernames_ in the class Chat.

* Added the field _emoji_status_custom_emoji_id_ to the class Chat.

#### __August 12, 2022
