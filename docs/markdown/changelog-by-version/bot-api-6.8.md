---
version: 6.8
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.8**

* Added the field _story_ to the class Message for messages with forwarded stories. Currently, it holds no information.

* Added the field _voter_chat_ to the class PollAnswer, to contain channel chat voters in Polls. For backward compatibility, the field _user_ in such objects will contain the user 136817688 (@Channel_Bot).

* Added the field _emoji_status_expiration_date_ to the class Chat.

* Added the method unpinAllGeneralForumTopicMessages.

* Increased to 512 characters the maximum length of the _startapp_ parameter in direct Web App links.

#### __April 21, 2023
