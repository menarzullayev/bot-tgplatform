---
version: 6.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.2**

**Custom Emoji Support**

* Added the MessageEntity type “custom_emoji”.

* Added the field _custom_emoji_id_ to the class MessageEntity for “custom_emoji” entities.

* Added the method getCustomEmojiStickers.

* Added the fields _type_ and _custom_emoji_id_ to the class Sticker.

* Added the field _sticker_type_ to the class StickerSet, describing the type of stickers in the set.

* The field _contains_masks_ has been removed from the documentation of the class StickerSet. The field is still returned in the object for backward compatibility, but new bots should use the field _sticker_type_ instead.

* Added the parameter _sticker_type_ to the method createNewStickerSet.

* The parameter _contains_masks_ has been removed from the documentation of the method createNewStickerSet. The parameter will still work for backward compatibility, but new bots should use the parameter _sticker_type_ instead.

**Web App Improvements**

* Added the field _isClosingConfirmationEnabled_ and the methods _enableClosingConfirmation_, _disableClosingConfirmation_, _showPopup_, _showAlert_, _showConfirm_ to the class WebApp.

* Added the field _is_premium_ to the class WebAppUser.

* Added the event _popupClosed_.

**Other Changes**

* Added the field _has_restricted_voice_and_video_messages_ to the class Chat to support the new setting.

#### __June 20, 2022
