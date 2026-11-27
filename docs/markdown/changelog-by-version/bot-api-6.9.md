---
version: 6.9
source: https://core.telegram.org/bots/api-changelog
---

**Bot API 6.9**

* Added the new administrator privileges _can_post_stories_, _can_edit_stories_ and _can_delete_stories_ to the classes ChatMemberAdministrator and ChatAdministratorRights.

* Added the parameters _can_post_stories_, _can_edit_stories_ and _can_delete_stories_ to the method promoteChatMember. Currently, bots have no use for these privileges besides assigning them to other administrators.

* Added the ability to set any header color for Web App using the method _setHeaderColor_.

* Added the field _CloudStorage_ to the class WebApp.

* Added the methods _requestWriteAccess_ and _requestContact_ to the class WebApp.

* Added Web App events _writeAccessRequested_ and _contactRequested_.

* Added the fields _from_request_ and _from_attachment_menu_ to the class WriteAccessAllowed.

* Added the fields _added_to_attachment_menu_ and _allows_write_to_pm_ to the class WebAppUser.

#### __August 18, 2023
