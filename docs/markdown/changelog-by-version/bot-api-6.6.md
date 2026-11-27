---
version: 6.6
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.6**

* Added the ability to set different bot descriptions for different user languages using the method setMyDescription.

* Added the ability to get the current bot description in the given language as the class BotDescription using the method getMyDescription.

* Added the ability to set different bot short descriptions for different user languages using the method setMyShortDescription.

* Added the ability to get the current bot short description in the given language as the class BotShortDescription using the method getMyShortDescription.

* Added the parameter _emoji_ to the method sendSticker to specify an emoji for just uploaded stickers.

* Added support for the creation of custom emoji sticker sets in createNewStickerSet.

* Added the parameter _needs_repainting_ to the method createNewStickerSet to automatically change the color of emoji based on context (e.g., use text color in messages, accent color in statuses, etc.).

* Added the field _needs_repainting_ to the class Sticker.

* Replaced the parameters _png_sticker_, _tgs_sticker_, _webm_sticker_, _emojis_ and _mask_position_ in the method addStickerToSet with the parameter _sticker_ of the type InputSticker.

* Added support for the creation of sticker sets with multiple initial stickers in createNewStickerSet by replacing the parameters _png_sticker_, _tgs_sticker_, _webm_sticker_, _emojis_ and _mask_position_ with the parameters _stickers_ and _sticker_format_.

* Added support for .WEBP files in createNewStickerSet and addStickerToSet.

* Added support for .WEBP, .TGS, and .WEBM files in uploadStickerFile by replacing the parameter _png_sticker_ in the method uploadStickerFile with the parameters _sticker_ and _sticker_format_.

* Added the ability to specify search keywords for stickers added to sticker sets.

* Added the method setCustomEmojiStickerSetThumbnail for editing the thumbnail of custom emoji sticker sets created by the bot.

* Added the method setStickerSetTitle for editing the title of sticker sets created by the bot.

* Added the method deleteStickerSet for complete deletion of a given sticker set that was created by the bot.

* Added the method setStickerEmojiList for changing the list of emoji associated with a sticker.

* Added the method setStickerKeywords for changing the search keywords assigned to a sticker.

* Added the method setStickerMaskPosition for changing the mask position of a mask sticker.

* Renamed the field _thumb_ in the classes Animation, Audio, Document, Sticker, Video, VideoNote, InputMediaAnimation, InputMediaAudio, InputMediaDocument, InputMediaVideo, StickerSet to _thumbnail_.

* Renamed the parameter _thumb_ in the methods sendAnimation, sendAudio, sendDocument, sendVideo, sendVideoNote to _thumbnail_.

* Renamed the method _setStickerSetThumb_ to setStickerSetThumbnail and its parameter _thumb_ to _thumbnail_.

* Renamed the fields _thumb_url_, _thumb_width_, and _thumb_height_ in the classes InlineQueryResultArticle, InlineQueryResultContact, InlineQueryResultDocument, InlineQueryResultLocation, and InlineQueryResultVenue to _thumbnail_url_, _thumbnail_width_, and _thumbnail_height_ respectively.

* Renamed the field _thumb_url_ in the classes InlineQueryResultPhoto and InlineQueryResultVideo to _thumbnail_url_.

* Renamed the fields _thumb_url_ and _thumb_mime_type_ in the classes InlineQueryResultGif, and InlineQueryResultMpeg4Gif to _thumbnail_url_ and _thumbnail_mime_type_ respectively.

#### __February 3, 2023
