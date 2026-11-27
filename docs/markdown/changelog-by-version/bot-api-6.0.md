---
version: 6.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.0**

* Added support for **Web Apps**, see the detailed manual here. (blog announcement)

* Added the class WebAppInfo and the fields _web_app_ to the classes KeyboardButton and InlineKeyboardButton.

* Added the class SentWebAppMessage and the method answerWebAppQuery for sending an answer to a Web App query, which originated from an inline button of the 'web_app' type.

* Added the class WebAppData and the field _web_app_data_ to the class Message.

* Added the class MenuButton and the methods setChatMenuButton and getChatMenuButton for managing the behavior of the bot's menu button in private chats.

* Added the class ChatAdministratorRights and the methods setMyDefaultAdministratorRights and getMyDefaultAdministratorRights for managing the bot's default administrator rights.

* Added support for t.me links that can be used to add the bot to groups and channels as an administrator.

* Added the field _last_synchronization_error_date_ to the class WebhookInfo.

* Renamed the field _can_manage_voice_chats_ to _can_manage_video_chats_ in the class ChatMemberAdministrator. The old field will remain temporarily available.

* Renamed the parameter _can_manage_voice_chats_ to _can_manage_video_chats_ in the method promoteChatMember. The old parameter will remain temporarily available.

* Renamed the fields _voice_chat_scheduled_, _voice_chat_started_, _voice_chat_ended_, and _voice_chat_participants_invited_ to _video_chat_scheduled_, _video_chat_started_, _video_chat_ended_, and _video_chat_participants_invited_ in the class Message. The old fields will remain temporarily available.

---

>

** WARNING! **
After the next update, only HTTPS links will be allowed in _login_url_ inline keyboard buttons.

---

#### __January 31, 2022
