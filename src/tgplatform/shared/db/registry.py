"""Model registratsiya hub'i — import side-effect bilan barcha jadvallarni Base.metadata'ga ulaydi.

Alembic env.py shuni import qiladi. Yangi modul qo'shilsa, uning
models'ini shu yerga import qiling.
"""

from tgplatform.modules.linked_accounts.infrastructure import models as _linked_accounts_models  # noqa: F401
from tgplatform.shared.i18n import models as _i18n_models  # noqa: F401
from tgplatform.shared.models import (  # noqa: F401
    analytics,
    billing,
    content,
    conversation,
    crm,
    invite,
    knowledge,
    moderation,
    refs,
    sessions,
    signup,
)
from tgplatform.shared.tenancy import models as _tenancy_models  # noqa: F401
