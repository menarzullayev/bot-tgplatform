---
version: 9.3
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 9.3**

**Topics in private chats**

* Added the field _has_topics_enabled_ to the class User, which can be used to determine whether forum topic mode is enabled for the bot in private chats.

* Added the method sendMessageDraft, allowing partial messages to be streamed to a user while being generated.

* Supported the fields _message_thread_id_ and _is_topic_message_ in the class Message for messages in private chats with forum topic mode enabled.

* Supported the parameter _message_thread_id_ in private chats with topics in the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendPaidMedia, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendPoll, sendDice, sendInvoice, sendGame, sendMediaGroup, copyMessage, copyMessages, forwardMessage, and forwardMessages, allowing bots to send a message to a specific topic.

* Supported the parameter _message_thread_id_ in private chats in the method sendChatAction, allowing bots to send chat actions to a specific topic in private chats.

* Supported the parameter _message_thread_id_ in private chats with topics in the method editForumTopic, deleteForumTopic, and unpinAllForumTopicMessages, allowing bots to manage topics in private chats.

* Added the field _is_name_implicit_ to the classes ForumTopic and ForumTopicCreated.

**Gifts**

* Added the methods getUserGifts and getChatGifts.

* Replaced the field _last_resale_star_count_ with the fields _last_resale_currency_ and _last_resale_amount_ in the class UniqueGiftInfo.

* Replaced the parameter _exclude_limited_ with the parameters _exclude_limited_upgradable_ and _exclude_limited_non_upgradable_ in the method getBusinessAccountGifts.

* Added the value “gifted_upgrade” as a possible value of _UniqueGiftInfo.origin_ for messages about the upgrade of a gift that was purchased after it was sent.

* Added the value “offer” as a possible value of _UniqueGiftInfo.origin_ for messages about the purchase of a gift through a purchase offer.

* Added the field _gift_upgrade_sent_ to the class Message.

* Added the field _gift_id_ to the class UniqueGift.

* Added the field _is_from_blockchain_ to the class UniqueGift.

* Added the parameter _exclude_from_blockchain_ in the method getBusinessAccountGifts, to filter out gifts that were assigned from the TON blockchain.

* Added the fields _personal_total_count_ and _personal_remaining_count_ to the class Gift.

* Added the field _is_premium_ to the classes Gift and UniqueGift.

* Added the field _is_upgrade_separate_ to the classes GiftInfo and OwnedGiftRegular.

* Added the class UniqueGiftColors that describes the color scheme for a user's name, replies to messages and link previews based on a unique gift.

* Added the field _has_colors_ to the class Gift.

* Added the field _colors_ to the class UniqueGift.

* Added the class GiftBackground and the field _background_ to the class Gift.

* Added the field _unique_gift_variant_count_ to the class Gift.

* Added the field _unique_gift_number_ to the classes GiftInfo and OwnedGiftRegular.

* Added the field _gifts_from_channels_ to the class AcceptedGiftTypes.

**Miscellaneous**

* Allowed bots to disable their main username if they have additional active usernames purchased on Fragment.

* Allowed bots to disable the right _can_restrict_members_ in channel chats.

* Added the method repostStory, allowing bots to repost stories across different business accounts they manage.

* Added the class UserRating and the field _rating_ to the class ChatFullInfo.

* Increased the maximum price for paid media to 25000 Telegram Stars.

* Added the field _paid_message_star_count_ to the class ChatFullInfo.

* Added the parameter _message_effect_id_ to the methods forwardMessage and copyMessage.

* Added the field _unique_gift_colors_ to the class ChatFullInfo.

* Added the field _completed_by_chat_ to the class ChecklistTask.

#### __August 15, 2025
