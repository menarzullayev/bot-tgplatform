---
version: 9.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 9.2**

**Checklists**

* Added the field _checklist_task_id_ to the class ReplyParameters, allowing bots to reply to a specific checklist task.

* Added the field _reply_to_checklist_task_id_ to the class Message.

**Gifts**

* Added the field _publisher_chat_ to the classes Gift and UniqueGift which can be used to get information about the chat that published a gift.

**Direct Messages in Channels**

* Added the field _is_direct_messages_ to the classes Chat and ChatFullInfo which can be used to identify supergroups that are used as channel direct messages chats.

* Added the field _parent_chat_ to the class ChatFullInfo which indicates the parent channel chat for a channel direct messages chat.

* Added the class DirectMessagesTopic and the field _direct_messages_topic_ to the class Message, describing a topic of a direct messages chat.

* Added the parameter _direct_messages_topic_id_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendPaidMedia, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendDice, sendInvoice, sendMediaGroup, copyMessage, copyMessages, forwardMessage and forwardMessages. This parameter can be used to send a message to a direct messages chat topic.

**Suggested Posts**

* Added the class SuggestedPostParameters and the parameter _suggested_post_parameters_ to the methods sendMessage, sendPhoto, sendVideo, sendAnimation, sendAudio, sendDocument, sendPaidMedia, sendSticker, sendVideoNote, sendVoice, sendLocation, sendVenue, sendContact, sendDice, sendInvoice, copyMessage, forwardMessage. This parameter can be used to send a suggested post to a direct messages chat topic.

* Added the method approveSuggestedPost, allowing bots to approve incoming suggested posts.

* Added the method declineSuggestedPost, allowing bots to decline incoming suggested posts.

* Added the field _can_manage_direct_messages_ to the classes ChatMemberAdministrator and ChatAdministratorRights.

* Added the parameter _can_manage_direct_messages_ to the method promoteChatMember.

* Added the field _is_paid_post_ to the class Message, which can be used to identify paid posts. Such posts must not be deleted for 24 hours to receive the payment.

* Added the class SuggestedPostPrice, describing the price of a suggested post.

* Added the class SuggestedPostInfo and the field _suggested_post_info_ to the class Message, describing a suggested post.

* Added the class SuggestedPostApproved and the field _suggested_post_approved_ to the class Message, describing a service message about the approval of a suggested post.

* Added the class SuggestedPostApprovalFailed and the field _suggested_post_approval_failed_ to the class Message, describing a service message about the failed approval of a suggested post.

* Added the class SuggestedPostDeclined and the field _suggested_post_declined_ to the class Message, describing a service message about the rejection of a suggested post.

* Added the class SuggestedPostPaid and the field _suggested_post_paid_ to the class Message, describing a service message about a successful payment for a suggested post.

* Added the class SuggestedPostRefunded and the field _suggested_post_refunded_ to the class Message, describing a service message about a payment refund for a suggested post.

#### __July 3, 2025
