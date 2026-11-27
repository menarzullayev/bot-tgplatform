---
version: 3.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 3.4**.

* Bots can now send and receive Live Locations. Added new field _live_period_ to the sendLocation method and the editMessageLiveLocation and stopMessageLiveLocation methods as well as the necessary objects for inline bots.

* Bots can use the new setChatStickerSet and deleteChatStickerSet methods to manage group sticker sets.

* The getChat request now returns the group's sticker set for supergroups if available.

* Bots now receive entities from media captions in the new field _caption_entities_ in Message.

#### __August 23, 2017
