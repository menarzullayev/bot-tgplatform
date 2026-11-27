---
version: 8.0
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 8.0**

>

Bot API 8.0 introduces **10 powerful new features** for Mini Apps - including the ability to enter full-screen mode, launch from home screen shortcuts, offer subscription plans and more. Check out all the details in our dedicated blog and Mini App documentation.

**Star Subscriptions**

* Bots now support **paid subscriptions** powered by Telegram Stars - **monetizing their efforts** with multiple tiers of content and features.

* Added the parameter _subscription_period_ to the method createInvoiceLink to support the creation of links that are billed periodically.

* Added the parameter _business_connection_id_ to the method createInvoiceLink to support the creation of invoice links on behalf of business accounts.

* Added the fields _subscription_expiration_date_, _is_recurring_ and _is_first_recurring_ to the class SuccessfulPayment.

* Added the method editUserStarSubscription.

* Added the field _subscription_period_ to the class TransactionPartnerUser.

**Full-screen Mode**

* Mini Apps are now able to become full-screen in both portrait and **landscape mode** - allowing them to host **more games**, play **widescreen media** and support **immersive** user experiences.

* Added the methods _requestFullscreen_ and _exitFullscreen_ to the class WebApp to toggle full-screen mode.

* Added the fields _safeAreaInset_ and _contentSafeAreaInset_ to the class WebApp, allowing Mini Apps to ensure that their content properly respects the device's safe area margins.

* Further added the fields _isActive_ and _isFullscreen_ to the class WebApp.

* Added the events _activated_, _deactivated_, _safeAreaChanged_, _contentSafeAreaChanged_, _fullscreenChanged_ and _fullscreenFailed_ for Mini Apps.

**Homescreen Shortcuts**

* Mini Apps can now be accessed via direct shortcuts added to the **home screen** of mobile devices.

* Added the method _addToHomeScreen_ to the class WebApp to create a shortcut for users to add to their home screens.

* Added the method _checkHomeScreenStatus_ to the class WebApp to determine the status and support of the home screen shortcut for the Mini App on the current device.

* Added the events _homeScreenAdded_ and _homeScreenChecked_ for Mini Apps.

**Emoji Status**

* Mini Apps can now prompt users to set their emoji status - or request access to later sync it automatically with in-game badges, third-party APIs and more.

* Added the method setUserEmojiStatus. The user must allow the bot to manage their emoji status.

* Added the method _setEmojiStatus_ to the class WebApp to let users manually confirm a custom emoji as their new status via a native dialog.

* Added the method _requestEmojiStatusAccess_ to the class WebApp for obtaining permission to later update a user's emoji status via the Bot API method setUserEmojiStatus.

* Added the events _emojiStatusSet_, _emojiStatusFailed_ and _emojiStatusAccessRequested_ for Mini Apps.

**Media Sharing and File Downloads**

* Users can now share media directly from Mini Apps - sending **referral codes**, custom memes, artwork and more to **any chat** or posting them as a story.

* Added the class PreparedInlineMessage and the method savePreparedInlineMessage, allowing bots to suggest users to send a specific message from a Mini App via the method shareMessage.

* Added the method _shareMessage_ to the class WebApp to share media from Mini Apps to Telegram chats.

* Added the method _downloadFile_ to the class WebApp, introducing support for a **native popup** that prompts users to download files from the Mini App.

* Added the events _shareMessageSent_, _shareMessageFailed_ and _fileDownloadRequested_ for Mini Apps.

**Geolocation Access**

* Mini Apps can now request geolocation access to users, allowing them to build virtually any location-based service, from **games** with dynamic points of interest to **interactive maps** for events.

* Added the field _LocationManager_ to the class WebApp.

* Added the events _locationManagerUpdated_ and _locationRequested_ for Mini Apps.

**Device Motion Tracking**

* Mini Apps can now track detailed device motion data, allowing them to implement better productivity tools, immersive **VR experiences** and more.

* Added the fields _isOrientationLocked_, _Accelerometer_, _DeviceOrientation_ and _Gyroscope_ to the class WebApp.

* Added the methods _lockOrientation_ and _unlockOrientation_ to the class WebApp to control the screen orientation.

* Added the events _accelerometerStarted_, _accelerometerStopped_, _accelerometerChanged_, _accelerometerFailed_, _deviceOrientationStarted_, _deviceOrientationStopped_, _deviceOrientationChanged_, _deviceOrientationFailed_, _gyroscopeStarted_, _gyroscopeStopped_, _gyroscopeChanged_, _gyroscopeFailed_ for Mini Apps.

**Gifts**

* Bots can now send Paid Gifts to users in exchange for Telegram Stars.

* Added the classes Gift and Gifts and the method getAvailableGifts, allowing bots to get all gifts available for sending.

* Added the method sendGift, allowing bots to send gifts to users.

* Added the field _gift_ to the class TransactionPartnerUser.

**Loading Screen Customization**

* Mini Apps can customize their loading screen, adding **their own icon** and **specific colors** for light and dark themes.

* You can access these customization settings in @BotFather via _/mybots > Select Bot > Bot Settings > Configure Mini App > Enable Mini App_

**Hardware-specific Optimizations**

* Mini Apps running on Android can now receive basic information about a device's processing hardware, allowing them to **optimize user experience** based on the device's capabilities.

* This information includes the OS, App and SDK's respective versions as well as the device's model and performance class.

** General **

* Added the field _photo_url_ to the class WebAppUser for all bots, allowing Mini Apps to access a user's profile photo if their privacy settings allow for it.

* Third parties (e.g., Mini App builders) that receive or process data on behalf of Mini Apps are now able to validate it without knowing the App's bot token.

* Debugging options have been expanded to include full support for **iOS devices**. You can use these tools to find app-specific issues in your Mini App.

---

>

** WARNING! **
Starting December 1, 2024 messages with video that are sent, copied or forwarded to groups and channels with a sufficiently large audience can be automatically scheduled by the server until the respective video is reencoded. Such messages will have 0 as their message identifier and can't be used before they are actually sent.

#### __October 31, 2024
