---
version: 5.2
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 5.2**

* Support for Payments 2.0, see this manual for more details about the **Bot Payments API**.

* Added the type InputInvoiceMessageContent to support sending invoices as inline query results.

* Allowed sending invoices to group, supergroup and channel chats.

* Added the fields _max_tip_amount_ and _suggested_tip_amounts_ to the method sendInvoice to allow adding optional tips to the payment.

* The parameter _start_parameter_ of the method sendInvoice became optional. If the parameter isn't specified, the invoice can be paid directly from forwarded messages.

* Added the field _chat_type_ to the class InlineQuery, containing the type of the chat, from which the inline request was sent.

* Added the type VoiceChatScheduled and the field _voice_chat_scheduled_ to the class Message.

* Fixed an error in sendChatAction documentation to correctly mention “record_voice” and “upload_voice” instead of “record_audio” and “upload_audio” for related to voice note actions. Old action names will still work for backward compatibility.

---

>

** WARNING! **
After the next Bot API update (Bot API 5.3) there will be a one-time change of the value of the field `file_unique_id` in objects of the type PhotoSize and of the fields `small_file_unique_id` and `big_file_unique_id` in objects of the type ChatPhoto.

---

>

** WARNING! **
Service messages about non-bot users joining the chat will be soon removed from large groups. We recommend using the “chat_member” update as a replacement.

---

>

** WARNING! **
After one of the upcoming Bot API updates, user identifiers will become bigger than `2^31 - 1` and it will be no longer possible to store them in a signed 32-bit integer type. User identifiers will have up to 52 significant bits, so a 64-bit integer or double-precision float type would still be safe for storing them. Please make sure that your code can correctly handle such user identifiers.

---

#### __March 9, 2021
