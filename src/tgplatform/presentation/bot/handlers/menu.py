"""Asosiy menyu + navigatsiya — botda Mini App'siz to'liq UX shell.

`/menu` asosiy menyuni ko'rsatadi; `nav:<key>` callback'lari modullarga o'tadi.
Analitika real grafik-rasm (matplotlib PNG) yuboradi. Qolgan modullar keyingi
bosqichda FSM oqimlari bilan to'ldiriladi. Import paytida tarmoq/DB chaqiruvi yo'q.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from tgplatform.modules.analytics.infrastructure.charts import render_stats_png
from tgplatform.modules.analytics.infrastructure.service import stats
from tgplatform.presentation.bot.keyboards.menu import (
    MODULES,
    NAV_PREFIX,
    build_back_button,
    build_main_menu,
)
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="menu")

_LABELS: dict[str, str] = dict(MODULES)

#: Modul tugmasi bosilganda ko'rsatiladigan kirish-yo'riq (mavjud oqim buyrug'i).
_ENTRY: dict[str, str] = {
    "content": "📝 Post yaratish: /post",
    "ai": "🤖 AI Chatbot sozlamalari: /ai",
    "moderation": "🛡 Moderatsiya: /modsettings · /ban · /whitelist · /modstats",
    "monitor": "🛰 Kuzatuv (rozilik bilan): «.add <user_id|username>» · .list · .status",
    "crm": "👥 Kontaktlar: /contacts",
    "billing": "⭐️ Balans va kvota: /balance",
    "onboarding": "🚀 Sozlash sehrgari: /onboarding",
}


@router.message(Command("menu"))
async def handle_menu(message: Message, tenant: TenantContext) -> None:
    await message.answer("🏠 Asosiy menyu — modulni tanlang:", reply_markup=build_main_menu())


@router.callback_query(F.data.startswith(NAV_PREFIX))
async def handle_nav(callback: CallbackQuery, tenant: TenantContext) -> None:
    # Eski/erishib bo'lmaydigan xabarlarni xavfsiz e'tiborsiz qoldiramiz.
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    key = (callback.data or "").removeprefix(NAV_PREFIX)
    await callback.answer()

    if key == "home":
        await callback.message.edit_text(
            "🏠 Asosiy menyu — modulni tanlang:", reply_markup=build_main_menu()
        )
        return

    if key == "analytics":
        async with session_scope() as session:
            result = await stats(session, tenant.tenant_id, chat_id=0)
        png = render_stats_png(result)
        await callback.message.answer_photo(
            BufferedInputFile(png, filename="analitika.png"),
            caption=(
                "📈 Analitika — faollik va media taqsimot.\n"
                "(Namuna ko'rinish; kanal ulangach real ma'lumot bilan to'ladi.)"
            ),
            reply_markup=build_back_button(),
        )
        return

    label = _LABELS.get(key, key)
    hint = _ENTRY.get(key)
    body = f"{label}\n\n{hint}" if hint else f"{label}\n\n🚧 Bu bo'lim tez orada."
    await callback.message.edit_text(body, reply_markup=build_back_button())
