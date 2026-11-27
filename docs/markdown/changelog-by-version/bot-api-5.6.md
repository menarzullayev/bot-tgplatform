---
version: 5.6
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 5.6**

* Improved support for Protected Content.

* Added the parameter _protect_content_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, sendMediaGroup, copyMessage, forwardMessage to allow sending messages with protected content to any chat.

* Added support for spoiler entities, which will work in Telegram versions released after December 30, 2021. Older clients will display _unsupported message_.

* Added new MessageEntity type “spoiler”.

* Added the ability to specify spoiler entities using HTML and MarkdownV2 formatting options.

#### __December 7, 2021
