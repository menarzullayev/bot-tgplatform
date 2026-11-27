---
version: 7.9
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.9**

* Added support for Super Channels, allowing received channel messages to have users or other channels as their senders.

* Added the ability to send paid media to any chat.

* Added the parameter _business_connection_id_ to the method sendPaidMedia, allowing bots to send paid media on behalf of a business account.

* Added the field _paid_media_ to the class TransactionPartnerUser for transactions involving paid media.

* Added the fields _subscription_period_ and _subscription_price_ to the class ChatInviteLink.

* Added the method createChatSubscriptionInviteLink, allowing bots to create subscription invite links.

* Added the method editChatSubscriptionInviteLink, allowing bots to edit the _name_ of subscription invite links.

* Added the field _until_date_ to the class ChatMemberMember for members with an active subscription.

* Added support for paid reactions and the class ReactionTypePaid.

#### __July 31, 2024
