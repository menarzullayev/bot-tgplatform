---
version: 8.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 8.3**

* Added the parameter _chat_id_ to the method sendGift, allowing bots to send gifts to channel chats.

* Added the field _can_send_gift_ to the class ChatFullInfo.

* Added the class TransactionPartnerChat describing transactions with chats.

* Added the fields _cover_ and _start_timestamp_ to the class Video, containing a message-specific cover and a start timestamp for the video.

* Added the parameters _cover_ and _start_timestamp_ to the method sendVideo, allowing bots to specify a cover and a start timestamp for the videos they send.

* Added the fields _cover_ and _start_timestamp_ to the classes InputMediaVideo and InputPaidMediaVideo, allowing bots to edit video cover and start timestamp and specify them for videos in albums and paid media.

* Added the parameter _video_start_timestamp_ to the methods forwardMessage and  copyMessage, allowing bots to change the start timestamp for forwarded and copied videos.

* Allowed to add reactions to most types of service messages.

#### __January 1, 2025
