---
version: 6.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.4**

* Added the field _is_persistent_ to the class ReplyKeyboardMarkup, allowing to control when the keyboard is shown.

* Added the parameter _has_spoiler_ to the methods sendPhoto, sendVideo, and sendAnimation.

* Added the field _has_spoiler_ to the classes InputMediaPhoto, InputMediaVideo, and InputMediaAnimation.

* Added the field _has_media_spoiler_ to the class Message.

* The parameters _name_ and _icon_custom_emoji_id_ of the method editForumTopic are now optional. If they are omitted, the existing values are kept.

* Added the classes ForumTopicEdited, GeneralForumTopicHidden, GeneralForumTopicUnhidden, and WriteAccessAllowed and the fields _forum_topic_edited_, _general_forum_topic_hidden_, _general_forum_topic_unhidden_, and _write_access_allowed_ to the class Message.

* Added the methods editGeneralForumTopic, closeGeneralForumTopic, reopenGeneralForumTopic, hideGeneralForumTopic, unhideGeneralForumTopic for managing the General topic in forums.

* Added the parameter _message_thread_id_ to the method sendChatAction for sending chat actions to a specific message thread or a forum topic.

* Added the field _has_hidden_members_ to the class Chat. Note that the method getChatMember is only guaranteed to work if the bot is an administrator in the chat.

* Added the field _has_aggressive_anti_spam_enabled_ to the class Chat.

* Added Web App events _qrTextReceived_ and _clipboardTextReceived_.

* Added the field _platform_ to the class WebApp.

* Added the methods _showScanQrPopup_, _closeScanQrPopup_, and _readTextFromClipboard_ to the class WebApp.

* Added the parameter _options_ to the method _openLink_ of the class WebApp.

#### __November 5, 2022
