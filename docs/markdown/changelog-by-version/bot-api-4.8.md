---
version: 4.8
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 4.8**

* Supported explanations for Quizzes 2.0. Add explanations by specifying the parameters _explanation_ and _explanation_parse_mode_ in the method sendPoll.

* Added the fields _explanation_ and _explanation_entities_ to the Poll object.

* Supported timed polls that automatically close at a certain date and time. Set up by specifying the parameter _open_period_ or _close_date_ in the method sendPoll.

* Added the fields _open_period_ and _close_date_ to the Poll object.

* Supported the new darts animation for the dice mini-game. Choose between the default dice animation and darts animation by specifying the parameter _emoji_ in the method sendDice.

* Added the field _emoji_ to the Dice object.

#### __March 30, 2020
