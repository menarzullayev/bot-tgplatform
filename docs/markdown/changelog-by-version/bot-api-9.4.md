---
version: 9.4
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 9.4**

* Allowed bots to use custom emoji in messages directly sent by the bot to private, group and supergroup chats if the owner of the bot has a Telegram Premium subscription.

* Allowed bots to create topics in private chats using the method createForumTopic.

* Allowed bots to prevent users from creating and deleting topics in private chats through a new setting in the @BotFather Mini App.

* Added the field _allows_users_to_create_topics_ to the class User.

* Added the field _icon_custom_emoji_id_ to the classes KeyboardButton and InlineKeyboardButton, allowing bots to show a custom emoji on buttons if they are able to use custom emoji in the message.

* Added the field _style_ to the classes KeyboardButton and InlineKeyboardButton, allowing bots to change the color of buttons.

* Added the class ChatOwnerLeft and the field _chat_owner_left_ to the class Message.

* Added the class ChatOwnerChanged and the field _chat_owner_changed_ to the class Message.

* Added the methods setMyProfilePhoto and removeMyProfilePhoto, allowing bots to manage their profile picture.

* Added the class VideoQuality and the field _qualities_ to the class Video allowing bots to get information about other available qualities of a video.

* Added the field _first_profile_audio_ to the class ChatFullInfo.

* Added the class UserProfileAudios and the method getUserProfileAudios, allowing bots to fetch a list of audios added to the profile of a user.

* Added the field _rarity_ to the class UniqueGiftModel.

* Added the field _is_burned_ to the class UniqueGift.

### __2025

#### __December 31, 2025
