---
version: 2.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 2.3**

* Modified **bot privacy mode** for the sake of consistency.

*

Your bot can now get **updates about posts in channels**. Added new fields _channel_post_ and _edited_channel_post_ to Update.

*

You can now update high scores to a lower value by using the new _force_ parameter in setGameScore. Handy for punishing **cheaters** or fixing errors in your game's High Score table.

* Starting today, messages with high scores will be updated with new high scores by default. Use _disable_edit_message_ in setGameScore if you don't want this.

* The _edit_message_ parameter from setGameScore is no longer in use. For backward compatibility, it will be taken into account for a while, unless _disable_edit_message_ is passed explicitly.

* Added the new field _forward_from_message_id_ to Message.

* Added the new parameter _cache_time_ to answerCallbackQuery. Will eventually work in Telegram apps - somewhere after version 3.14, maybe 3.15.

* Renamed _hide_keyboard_ to _remove_keyboard_ in ReplyKeyboardRemove for clarity. _hide_keyboard_ will still work for a while for backward compatibility.

#### __October 3, 2016

**Bot API 2.2.** Introducing a new Gaming Platform! See this introduction for a brief overview.
If you're not a developer, you may like **this user-friendly blog post** better.

* New tools for building **HTML5 games**.

* New method sendGame, new object InlineQueryResultGame, new field _game_ in Message.

* New parameter _url_ in answerCallbackQuery. Create a game and accept the conditions using Botfather to send custom urls that open your games for the user.

* New field _callback_game_ in InlineKeyboardButton, new fields _game_short_name_ and _chat_instance_ in CallbackQuery, new object CallbackGame.

* New methods setGameScore and getGameHighScores.

**Other changes**

* Making life easier for webhook users. Added a detailed **Guide to All Things Webhook** that describes every pothole you can run into on the webhook road.

*

New method getWebhookInfo to check current webhook status.

*

Added the option to specify an **HTTP URL** for a file in all methods where InputFile or _file_id_ can be used (except voice messages). Telegram will get the file from the specified URL and send it to the user. Files must be smaller than 5 MB for photos and smaller than 20 MB for all other types of content.

* Use the new _url_ parameter in answerCallbackQuery to create buttons that open your bot with user-specific parameters.

* Added new field _switch_inline_query_current_chat_ in InlineKeyboardButton.

* Added _caption_ fields to sendAudio, sendVoice, InlineQueryResultAudio, InlineQueryResultVoice, InlineQueryResultCachedAudio, and InlineQueryResultCachedVoice.

* New field _all_members_are_administrators_ in the Chat object.

* Certain server responses may now contain the new _parameters_ field with expanded info on errors that occurred while processing your requests.

#### __May 25, 2016

* Inline keyboards may now be used in group chats. Channels coming soon.

* Check out @vote and @like for examples.

#### __May 22, 2016

* **Bot API 2.1.** Added more tools for group administrator bots. Your bot can now get a list of administrators and members count in a group, check a user's current status (administrator, creator, left the group, kicked from the group), and leave a group.

* Added new methods: getChat, leaveChat, getChatAdministrators, getChatMember, getChatMembersCount.

* Added support for edited messages and new mentions from Telegram v.3.9. New fields: _edited_message_ in Update, _edit_date_ in Message, _user_ in MessageEntity. New value _text_mention_ for the _type_ field in MessageEntity.

#### __May 12, 2016

* Added consistency to what messages bots get in groups and supergroups. See updated FAQ for details »

#### __May 6, 2016

* Added the field _emoji_ to the Sticker object. Your bot can now know the emoji a sticker corresponds to.

* Added the field _forward_from_chat_ to the Message object for messages forwarded from channels.

#### __April 9, 2016

Introducing **Bot API 2.0**. Check out this page for a review of this major update.

* New **inline keyboards** with **callback** and **URL buttons**. Added new objects InlineKeyboardMarkup, InlineKeyboardButton and CallbackQuery, added _reply_markup_ fields to all InlineQueryResult objects. Added field _callback_query_ to the Update object, new method answerCallbackQuery.

* Bots can now **edit** their messages. Added methods editMessageText, editMessageCaption, editMessageReplyMarkup.

* Bots can request **location** and **phone number** from the user. The _keyboard_ field in the object ReplyKeyboardMarkup now supports KeyboardButton, a new object that can have the fields _request_location_ and _request_contact_.

**Inline bots**

* Added support for all content types available on Telegram. **19 types** of InlineQueryResult objects are now supported.

* Inline bots can now **substitute** all kinds of content with text. Added 4 types of InputMessageContent objects.

* Your inline bot can also ask users for permission to use their location. Added the new Botfather command `/setinlinegeo`, added field _location_ to the InlineQuery object, added fields _location_ and _inline_message_id_ to the ChosenInlineResult object.

* Added an easy way to **switch** between inline mode and a private chat with the bot - useful for settings, establishing external connections and teaching users how to use your bot in inline mode. Added parameters _switch_pm_text_ and _switch_pm_parameter_ to the method answerInlineQuery.

**Miscellaneous**

* Added group **administration** tools. New methods kickChatMember and unbanChatMember.

* Added fields _venue_, _pinned_message_ and _entities_ to the Message object. Added new objects MessageEntity and Venue, new methods sendVenue and sendContact.

* Renamed the fields _new_chat_participant_ and _left_chat_participant_ of the Message object to _new_chat_member_ and _left_chat_member_.

#### __February 20, 2016

* Added the _disable_notification_ parameter to all methods that send messages or any kind.

* Removed backward compatibility from the method sendAudio. Voice messages now must be sent using the method sendVoice. There is no more need to specify a non-empty title or performer while sending the audio by _file_id_.

#### __January 20, 2016

* By the way, you can use both HTML-style and markdown-style formatting in your bot's messages to send bold, italic or fixed-width text and inline links. All official Telegram clients support this. See Formatting options for details.

#### __January 14, 2016

* You can now collect feedback on which results provided by your inline bot get chosen by the users. Added the `setinlinefeedback` command for Botfather, new type ChosenInlineResult, new field _chosen_inline_result_ to the Update object.

#### __January 4, 2016

* Added support for Inline Mode, a new way for people to contact your bot by typing its username and a query in the text input field in any chat. Enable by sending `/setinline` to @BotFather.

* New optional field _inline_query_ added to the Update object.

* Added new method answerInlineQuery and new objects InlineQuery, InlineQueryResultArticle, InlineQueryResultPhoto, InlineQueryResultGif, InlineQueryResultMpeg4Gif and InlineQueryResultVideo.

### __2015

#### __November, 2015

* Added support for supergroups. The _Type_ field in the Chat object can now contain 'supergroup'.

* New optional fields added to the Message object: _supergroup_chat_created_, _migrate_to_chat_id_, _migrate_from_chat_id_ and _channel_chat_created_.

#### __October 8, 2015

* Added initial channel support for bots (no Telegram clients support this at the moment, please wait for updates):

* The _Chat_ field in the Message is now of the new type Chat.

* You can now pass a channel username (in the format `@channelusername`) in the place of _chat_id_ in all methods (and instead of _from_chat_id_ in forwardMessage). For this to work, the bot must be an administrator in the channel (and that's exactly what Telegram clients don't support yet - adding bots as administrators coming soon).

#### __September 18, 2015

* Bots can now download files and media sent by users.

* Added getFile and File.

#### __September 7, 2015

* You can now pass parameters using _application/json_ (please note that this doesn't work for file uploads: use _multipart/form-data_ to upload files).

* Added very basic markdown support. New field _parse_mode_ added to sendMessage. For the moment messages with markdown will be displayed correctly only in Telegram for **Android**. Other official apps will catch up soon.

#### __August 29, 2015

* Added support for self-signed certificates: upload your certificate using the _certificate_ parameter in the setWebhook method.

* You can now make new requests when responding to webhook updates.

#### __August 15, 2015

* Added new type **Voice** and new method **sendVoice** for sending voice messages.

* Earlier **Audio** and **sendAudio** should now be used for sending music files. Telegram clients will show such files in the in-app music player. If you were using **sendAudio** for your bot to send voice messages, please use **sendVoice** instead.

* Added optional fields _performer_, _title_ to the **Audio** object and **sendAudio** method.

* Added optional field _voice_ to the **Message** object.

#### __July 2015

* The **thumb** field is now optional for Video, Sticker and Document objects

* The API now supports both video and photo captions. The **caption** field has been removed from the Video object and added to the Message object instead.

* **caption** and **duration** optional fields have been added to the sendVideo method.

* Fixed typo: **user_id** in the Contact object is now correctly labeled as Integer, not String

#### __June 24, 2015

The bot platform is officially launched.

>

**Back to the Bot API Manual »**
