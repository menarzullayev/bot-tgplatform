---
version: 4.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.0**.

* Added support for **Telegram Passport**. See the official announcement on the blog and the manual for details.

* Added support for **editing the media content of messages**: added the method editMessageMedia and new types InputMediaAnimation, InputMediaAudio, and InputMediaDocument.

* Added the field _thumb_ to the Audio object to contain the thumbnail of the album cover to which the music file belongs.

* Added support for attaching custom thumbnails to uploaded files. For animations, audios, videos and video notes, which are less than 10 MB in size, thumbnails are generated automatically.

* `tg://` URLs now can be used in inline keyboard url buttons and `text_link` message entities.

* Added the method sendAnimation, which can be used instead of sendDocument to send animations, specifying their duration, width and height.

* Added the field animation to the Message object. For backward compatibility, when this field is set, the _document_ field will be also set.

* Added two new MessageEntity types: _cashtag_ and _phone_number_.

* Added support for Foursquare venues: added the new field _foursquare_type_ to the objects Venue, InlineQueryResultVenue and InputVenueMessageContent, and the parameter _foursquare_type_ to the sendVenue method.

* You can now create inline mentions of users, who have pressed your bot's callback buttons.

* You can now use the `Retry-After` response header to configure the delay after which the Bot API will retry the request after an unsuccessful response from a webhook.

* If a webhook returns the HTTP error `410 Gone` for all requests for more than 23 hours successively, it can be automatically removed.

* Added vCard support when sharing contacts: added the field _vcard_ to the objects Contact, InlineQueryResultContact, InputContactMessageContent and the method sendContact.

#### __February 13, 2018
