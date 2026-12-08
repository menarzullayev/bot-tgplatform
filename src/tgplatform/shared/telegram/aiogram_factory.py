"""aiogram 3 Bot + Dispatcher fabrikasi va ko'p-tokenli registry.

Ushbu modul faqat ``aiogram`` (to'liq type-hint'langan) kutubxonasiga tayanadi,
shu sababli modul-darajadagi import xavfsiz. ``aiogram.Bot`` obyektini yaratish
TARMOQQA chiqmaydi — haqiqiy ulanish (``get_me``, ``get_updates`` va h.k.) faqat
metod chaqirilganda sodir bo'ladi. Demak bu yerda LIVE ulanish yo'q.

Dizayn:
    * :class:`BotRegistry` — token -> :class:`aiogram.Bot` keshi. Bir xil token
      uchun bitta ``Bot`` qayta ishlatiladi. ``bot.id`` (token prefiksidan
      sinxron olinadi) bo'yicha ham qidirish mumkin.
    * :func:`make_dispatcher` — har bir jarayon/sahna uchun yangi
      :class:`aiogram.Dispatcher`.

Lazy import: YO'Q. ``aiogram`` ``pyproject``'da ``runtime`` extras sifatida
e'lon qilingan va typed, shu bois to'g'ridan-to'g'ri import qilinadi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

if TYPE_CHECKING:
    from aiogram.fsm.storage.base import BaseStorage

__all__ = ["BotRegistry", "make_dispatcher"]


def _bot_id_from_token(token: str) -> int | None:
    """Token prefiksidan Telegram bot ID'sini tarmoqsiz ajratib oladi.

    aiogram token formatini ``<bot_id>:<auth_hash>`` ko'rinishida kutadi; ID
    qismi butun son. Format kutilmagan bo'lsa ``None`` qaytadi (registratsiya
    baribir davom etadi, ammo ID bo'yicha qidirish ishlamaydi).
    """
    head, _, _ = token.partition(":")
    try:
        return int(head)
    except ValueError:
        return None


class BotRegistry:
    """Ko'p-tokenli :class:`aiogram.Bot` keshi (tenant-aware platforma uchun).

    Har bir tenant'ning bot tokeni ``TenantBotRepo.reveal_token`` orqali
    deshifrlanadi va shu yerda ``register`` qilinadi. Registry global holatga ega
    emas — har bir ``BotRegistry`` instansiyasi mustaqil kesh saqlaydi, shu bois
    bir nechta tenant/jarayonni izolyatsiya qilish oson.

    TODO(tenant): Tenant -> token resolg'i bu klassdan tashqarida bo'ladi.
        Chaqiruvchi ``async with session_scope() as s`` ichida
        ``TenantBotRepo(s).reveal_token(bot)`` bilan tokenni ochib, so'ng
        ``registry.register(token)`` chaqiradi. Teskari yo'nalish — kelgan
        update'dagi ``bot.id`` -> tenant — ``TenantBot.bot_user_id`` ustuni
        bo'yicha qidiriladi (ushbu registry faqat ``bot_id -> Bot`` ni biladi,
        ``bot_id -> tenant_id`` emas).
    """

    def __init__(self, *, default: DefaultBotProperties | None = None) -> None:
        # token -> Bot (asosiy kesh; bir token bitta Bot obyekti)
        self._by_token: dict[str, Bot] = {}
        # bot_id -> token (tezkor qidiruv uchun teskari indeks)
        self._id_to_token: dict[int, str] = {}
        self._default: DefaultBotProperties = default or DefaultBotProperties(
            parse_mode=ParseMode.HTML,
        )

    def register(self, token: str) -> Bot:
        """Token uchun :class:`aiogram.Bot` qaytaradi (kesh: bir token = bir Bot).

        Bir xil token bilan qayta chaqirilsa, mavjud ``Bot`` qaytadi (yangi
        obyekt yaratilmaydi). Tarmoqqa chiqmaydi.
        """
        cached = self._by_token.get(token)
        if cached is not None:
            return cached

        bot = Bot(token=token, default=self._default)
        self._by_token[token] = bot
        bot_id = _bot_id_from_token(token)
        if bot_id is not None:
            self._id_to_token[bot_id] = token
        return bot

    def get(self, bot_id: int) -> Bot | None:
        """Telegram bot ID bo'yicha ro'yxatdan o'tgan ``Bot`` ni qaytaradi.

        Topilmasa (yoki token formati noto'g'ri bo'lib ID indekslanmagan
        bo'lsa) ``None`` qaytadi.
        """
        token = self._id_to_token.get(bot_id)
        if token is None:
            return None
        return self._by_token.get(token)

    @property
    def all_tokens(self) -> tuple[str, ...]:
        """Ro'yxatdan o'tgan barcha tokenlar (registratsiya tartibida)."""
        return tuple(self._by_token)

    async def close(self) -> None:
        """Barcha ``Bot`` sessiyalarini yopadi (HTTP klient resurslarini bo'shatadi).

        Bu LIVE ulanishni yopadi, yangi ochmaydi; idempotent emas bo'lsa-da,
        aiogram ``session.close()`` ni qayta chaqirishga bardosh beradi.
        """
        for bot in self._by_token.values():
            await bot.session.close()


def make_dispatcher(*, storage: BaseStorage | None = None) -> Dispatcher:
    """Yangi :class:`aiogram.Dispatcher` yaratadi (har sahna/jarayon uchun bittadan).

    Standart bo'yicha ``MemoryStorage`` ishlatiladi. Ishlab chiqarishda
    chaqiruvchi Redis/boshqa ``BaseStorage`` ni uzatishi mumkin. Bu funksiya
    tarmoqqa chiqmaydi — handlerlar/middleware'lar registratsiyasi chaqiruvchida
    bo'ladi.
    """
    return Dispatcher(storage=storage or MemoryStorage())
