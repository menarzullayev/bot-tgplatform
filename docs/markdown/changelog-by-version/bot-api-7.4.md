---
version: 7.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.4**

* Added support for payments in Telegram Stars by introducing the new currency “XTR”.

* The parameter _provider_token_ of the methods sendInvoice and createInvoiceLink must be omitted for payments in Telegram Stars.

* The field _provider_token_ in the class InputInvoiceMessageContent must be omitted for payments in Telegram Stars.

* Added the method refundStarPayment.

* Added the field _effect_id_ to the class Message.

* Added the parameter _message_effect_id_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, and sendMediaGroup.

* Added the field _show_caption_above_media_ to the classes Message, InputMediaAnimation, InputMediaPhoto, InputMediaVideo, InlineQueryResultGif, InlineQueryResultMpeg4Gif, InlineQueryResultPhoto, InlineQueryResultVideo, InlineQueryResultCachedGif, InlineQueryResultCachedMpeg4Gif, InlineQueryResultCachedPhoto, and InlineQueryResultCachedVideo.

* Added the parameter _show_caption_above_media_ to the methods sendAnimation, sendPhoto, sendVideo, copyMessage, and editMessageCaption.

* Added support for “expandable_blockquote” entities in received messages.

* Added support for “expandable_blockquote” entity parsing in “MarkdownV2” and “HTML” parse modes.

* Allowed to explicitly specify “expandable_blockquote” entities in formatted texts.

#### __May 6, 2024
