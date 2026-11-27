---
version: 7.11
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.11**

* Added the class CopyTextButton and the field _copy_text_ in the class InlineKeyboardButton allowing bots to send and receive inline buttons that copy arbitrary text.

* Added the parameter _allow_paid_broadcast_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendPaidMedia, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, sendMediaGroup and copyMessage.

* Added the class TransactionPartnerTelegramApi for transactions related to paid broadcasted messages.

* Introduced the ability to add media to existing text messages using the method editMessageMedia.

* Added support for hashtag and cashtag entities with a specified chat username that opens a search for the relevant tag within the specified chat.

---

>

** WARNING! **
Starting December 1, 2024 messages with video that are sent, copied or forwarded to groups and channels with a sufficiently large audience can be automatically scheduled by the server until the respective video is reencoded. Such messages will have 0 as their message identifier and can't be used before they are actually sent.

#### __September 6, 2024
