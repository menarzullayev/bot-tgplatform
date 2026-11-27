---
version: 9.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 9.0**

**Business Accounts**

* Added the class BusinessBotRights and replaced the field _can_reply_ with the field _rights_ of the type BusinessBotRights in the class BusinessConnection.

* Added the method readBusinessMessage, allowing bots to mark incoming messages as read on behalf of a business account.

* Added the method deleteBusinessMessages, allowing bots to delete messages on behalf of a business account.

* Added the method setBusinessAccountName, allowing bots to change the first and last name of a managed business account.

* Added the method setBusinessAccountUsername, allowing bots to change the username of a managed business account.

* Added the method setBusinessAccountBio, allowing bots to change the bio of a managed business account.

* Added the class InputProfilePhoto, describing a profile photo to be set.

* Added the methods setBusinessAccountProfilePhoto and removeBusinessAccountProfilePhoto, allowing bots to change the profile photo of a managed business account.

* Added the method setBusinessAccountGiftSettings, allowing bots to change the privacy settings pertaining to incoming gifts in a managed business account.

* Added the class StarAmount and the method getBusinessAccountStarBalance, allowing bots to check the current Telegram Star balance of a managed business account.

* Added the method transferBusinessAccountStars, allowing bots to transfer Telegram Stars from the balance of a managed business account to their own balance for withdrawal.

* Added the classes OwnedGiftRegular, OwnedGiftUnique, OwnedGifts and the method getBusinessAccountGifts, allowing bots to fetch the list of gifts owned by a managed business account.

* Added the method convertGiftToStars, allowing bots to convert gifts received by a managed business account to Telegram Stars.

* Added the method upgradeGift, allowing bots to upgrade regular gifts received by a managed business account to unique gifts.

* Added the method transferGift, allowing bots to transfer unique gifts owned by a managed business account.

* Added the classes InputStoryContentPhoto and InputStoryContentVideo representing the content of a story to post.

* Added the classes StoryArea, StoryAreaPosition, LocationAddress, StoryAreaTypeLocation, StoryAreaTypeSuggestedReaction, StoryAreaTypeLink, StoryAreaTypeWeather and StoryAreaTypeUniqueGift, describing clickable active areas on stories.

* Added the method postStory, allowing bots to post a story on behalf of a managed business account.

* Added the method editStory, allowing bots to edit stories they had previously posted on behalf of a managed business account.

* Added the method deleteStory, allowing bots to delete stories they had previously posted on behalf of a managed business account.

**Mini Apps**

* Added the field DeviceStorage, allowing Mini Apps to use persistent local storage on the user's device.

* Added the field SecureStorage, allowing Mini Apps to use a secure local storage on the user's device for sensitive data.

**Gifts**

* Added the classes UniqueGiftModel, UniqueGiftSymbol, UniqueGiftBackdropColors, and UniqueGiftBackdrop to describe the properties of a unique gift.

* Added the class UniqueGift describing a gift that was upgraded to a unique one.

* Added the class AcceptedGiftTypes describing the types of gifts that are accepted by a user or a chat.

* Replaced the field _can_send_gift_ with the field _accepted_gift_types_ of the type AcceptedGiftTypes in the class ChatFullInfo.

* Added the class GiftInfo and the field _gift_ to the class Message, describing a service message about a regular gift that was sent or received.

* Added the class UniqueGiftInfo and the field _unique_gift_ to the class Message, describing a service message about a unique gift that was sent or received.

**Telegram Premium**

* Added the method giftPremiumSubscription, allowing bots to gift a user a Telegram Premium subscription paid in Telegram Stars.

* Added the field _premium_subscription_duration_ to the class TransactionPartnerUser for transactions involving a Telegram Premium subscription purchased by the bot.

* Added the field _transaction_type_ to the class TransactionPartnerUser, simplifying the differentiation and processing of all transaction types.

**General**

* Increased the maximum price for paid media to 10000 Telegram Stars.

* Increased the maximum price for a subscription period to 10000 Telegram Stars.

* Added the class PaidMessagePriceChanged and the field _paid_message_price_changed_ to the class Message, describing a service message about a price change for paid messages sent to the chat.

* Added the field _paid_star_count_ to the class Message, containing the number of Telegram Stars that were paid to send the message.

#### __February 12, 2025
