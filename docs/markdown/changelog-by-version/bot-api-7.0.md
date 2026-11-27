---
version: 7.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.0**

**Reactions**

* Added the classes ReactionTypeEmoji and ReactionTypeCustomEmoji representing different types of reaction.

* Added updates about a reaction change on a message with non-anonymous reactions, represented by the class MessageReactionUpdated and the field _message_reaction_ in the class Update. The bot must explicitly allow the update to receive it.

* Added updates about reaction changes on a message with anonymous reactions, represented by the class MessageReactionCountUpdated and the field _message_reaction_count_ in the class Update. The bot must explicitly allow the update to receive it.

* Added the method setMessageReaction that allows bots to react to messages.

* Added the field _available_reactions_ to the class Chat.

**Replies 2.0**

* Added the ability to reply to messages in other chats or forum topics.

* Added the class ExternalReplyInfo and the field _external_reply_ of type ExternalReplyInfo to the class Message, containing information about a message that is replied to by the current message, but can be from another chat or forum topic.

* Added the ability to quote a part of the replied message.

* Added the class TextQuote and the field _quote_ of type TextQuote to the class _Message_, which contains the part of the replied message text or caption that is quoted in the current message.

* Added the class ReplyParameters and replaced parameters _reply_to_message_id_ and _allow_sending_without_reply_ in the methods copyMessage, sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, and sendMediaGroup with the field _reply_parameters_ of type ReplyParameters.

**Link Preview Customization**

* Allowed to explicitly specify the URL that will be used for link preview generation in outgoing text messages.

* Allowed to position link previews above the message text.

* Allowed to choose media size in link previews.

* Added the class LinkPreviewOptions and replaced the parameter _disable_web_page_preview_ with _link_preview_options_ in the methods sendMessage and editMessageText.

* Replaced the field _disable_web_page_preview_ with _link_preview_options_ in the class InputTextMessageContent.

* Added the field _link_preview_options_ to the class Message with information about the link preview options used to send the message.

**Block Quotation**

* Added support for “blockquote” entities in received messages.

* Added support for “blockquote” entity parsing in “MarkdownV2” and “HTML” parse modes.

* Allowed to explicitly specify “blockquote” entities in formatted texts.

**Multiple Message Actions**

* Added the method deleteMessages to allow the deletion of multiple messages in a single request.

* Added the method forwardMessages for forwarding of multiple messages in a single request.

* Added the method copyMessages for copying of multiple messages in a single request.

**Request for multiple users**

* Renamed the class _KeyboardButtonRequestUser_ to KeyboardButtonRequestUsers and added the field _max_quantity_ to it.

* Renamed the field _request_user_ in the class KeyboardButton to _request_users_. The old name will still work for backward compatibility.

* Added the class UsersShared.

* Replaced the field _user_shared_ in the class Message with the field _users_shared_.

**Chat Boost**

* Added updates about chat boost changes, represented by the classes ChatBoostUpdated and ChatBoostRemoved and the fields _chat_boost_ and _removed_chat_boost_ in the class Update. The bot must be an administrator in the chat to receive these updates.

* Added the classes ChatBoostSourcePremium, ChatBoostSourceGiftCode and ChatBoostSourceGiveaway, representing different sources of a chat boost.

* Added the method getUserChatBoosts for obtaining the list of all active boosts a user has contributed to a chat.

**Giveaway**

* Added the class Giveaway and the field _giveaway_ to the class Message for messages about scheduled giveaways.

* Added the class GiveawayCreated and the field _giveaway_created_ to the class Message for service messages about the creation of a scheduled giveaway.

* Added the class GiveawayWinners and the field _giveaway_winners_ to the class Message for messages about the completion of a giveaway with public winners.

* Added the class GiveawayCompleted and the field _giveaway_completed_ to the class Message for service messages about the completion of a giveaway without public winners.

**Web App Changes**

* Added the field _SettingsButton_ to the class WebApp.

* Added the fields _header_bg_color_, _accent_text_color_, _section_bg_color_, _section_header_text_color_, _subtitle_text_color_, _destructive_text_color_ to the class ThemeParams.

* Web Apps no longer close when the method _WebApp.openTelegramLink_ is called.

**Other Changes**

* Added support for the fields _emoji_status_custom_emoji_id_ and _emoji_status_expiration_date_ in the class Chat for non-private chats.

* Added the fields _accent_color_id_, _background_custom_emoji_id_, _profile_accent_color_id_, and _profile_background_custom_emoji_id_ to the class Chat.

* Added the field _has_visible_history_ to the class Chat.

* Added the class MessageOrigin and replaced the fields _forward_from_, _forward_from_chat_, _forward_from_message_id_, _forward_signature_, _forward_sender_name_, and _forward_date_ with the field _forward_origin_ of type MessageOrigin in the class Message.

* Improved documentation for the field _message_ of the class callbackQuery and the field _pinned_message_ of the class Message by adding the classes MaybeInaccessibleMessage and InaccessibleMessage.

#### __September 22, 2023
