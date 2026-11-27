---
version: 4.5
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.5**

* Added support for two new MessageEntity types, _underline_ and _strikethrough_.

* Added support for nested MessageEntity objects. Entities can now contain other entities. If two entities have common characters then one of them is fully contained inside the other.

* Added support for nested entities and the new tags `<u>/<ins>` (for underlined text) and `<s>/<strike>/<del>` (for strikethrough text) in parse mode HTML.

* Added a new parse mode, MarkdownV2, which supports nested entities and two new entities `__` (for underlined text) and `~` (for strikethrough text). Parse mode Markdown remains unchanged for backward compatibility.

* Added the field _file_unique_id_ to the objects Animation, Audio, Document, PassportFile, PhotoSize, Sticker, Video, VideoNote, Voice, File and the fields _small_file_unique_id_ and _big_file_unique_id_ to the object ChatPhoto. The new fields contain a unique file identifier, which is supposed to be the same over time and for different bots, but can't be used to download or reuse the file.

* Added the field _custom_title_ to the ChatMember object.

* Added the new method setChatAdministratorCustomTitle to manage the custom titles of administrators promoted by the bot.

* Added the field _slow_mode_delay_ to the Chat object.

#### __July 29, 2019
