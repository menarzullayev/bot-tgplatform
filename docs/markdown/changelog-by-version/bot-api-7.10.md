---
version: 7.10
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 7.10**

* Added updates about purchased paid media, represented by the class PaidMediaPurchased and the field _purchased_paid_media_ in the class Update.

* Added the ability to specify a payload in sendPaidMedia that is received back by the bot in TransactionPartnerUser and _purchased_paid_media_ updates.

* Added the field _prize_star_count_ to the classes GiveawayCreated, Giveaway, GiveawayWinners and ChatBoostSourceGiveaway.

* Added the field _is_star_giveaway_ to the class GiveawayCompleted.

* Added the field _SecondaryButton_ to the class WebApp.

* Added the event _secondaryButtonClicked_ for Mini Apps.

* Added the field _bottomBarColor_ and the method _setBottomBarColor_ to the class WebApp.

* Added the field _bottom_bar_bg_color_ to the class ThemeParams.

#### __August 14, 2024
