"""Tenant-scoped async round-robin userbot session pool.

`SessionPool` bitta tenant uchun yaratiladi: shu tenant'ning USERBOT turidagi
faol `TenantBot` yozuvlarini DB'dan o'qiydi, `decrypt_secret` orqali
session_string'ni ochadi va kurigram (pyrogram) Client'larini round-robin
tarzda beradi.

Dizayn:
- Import paytida HECH QANDAY tarmoq/Telegram chaqiruvi yo'q. Kurigram Client
  birinchi `acquire()` da LAZY yaratiladi va `Slot.client` da keshlanadi.
- `kurigram` o'rnatilmagan bo'lishi mumkin — import xatosi graceful tutiladi
  va tushunarli `RuntimeError` ko'tariladi (None qaytarmaymiz, chunki acquire
  doim ishlaydigan client va'da qiladi).
- FloodWait-aware: `mark_flood_wait(bot_id, seconds)` slot'ni cooldown'ga qo'yadi;
  `acquire()` cooldown tugamagan slot'larni o'tkazib yuboradi (oddiy skeleton).
- `mark_banned(bot_id)` slot'ni xotirada faolsizlantiradi va DB'da
  `is_active=False` qiladi (TenantBotRepo orqali, tenant-scoped).

Reuse: project01/osint_bot/sessions/manager.py — global state/sqlite o'rniga
tenant-scoped, async va lazy DB yuklash bilan qayta yozilgan.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from tgplatform.core.config import get_settings
from tgplatform.core.db.session import session_scope
from tgplatform.core.tenancy.models import BotKind
from tgplatform.core.tenancy.repo import TenantBotRepo

if TYPE_CHECKING:
    # Faqat type-checking uchun; runtime'da kurigram import qilinmaydi.
    # kurigram `pyrogram` nomi bilan keladi va Client'ni explicit eksport qilmaydi.
    from pyrogram import Client  # type: ignore[attr-defined]


class SessionPoolError(RuntimeError):
    """Pool bilan bog'liq xatolar (sessiya yo'q, kurigram o'rnatilmagan, ...)."""


@dataclass(slots=True)
class _Slot:
    """Pool ichidagi bitta userbot sessiyasi (TenantBot bilan 1:1)."""

    bot_id: int
    session_string: str
    is_active: bool = True
    #: monotonik vaqt: shu paytgacha slot FloodWait sababli band (0 = band emas).
    flood_until: float = 0.0
    #: Lazy yaratilgan kurigram Client (birinchi acquire'da to'ldiriladi).
    client: Client | None = field(default=None, repr=False)

    def available(self, *, now: float) -> bool:
        return self.is_active and self.flood_until <= now


class SessionPool:
    """Bitta tenant uchun userbot sessiyalarini round-robin beruvchi async pool.

    Foydalanish:
        pool = SessionPool(tenant_id=42)
        await pool.load()                  # DB'dan slot'larni yuklaydi (bir marta)
        client, bot_id = await pool.acquire()
        ...
        pool.mark_flood_wait(bot_id, 30)   # FloodWait ushlangan bo'lsa
        pool.mark_banned(bot_id)           # ban ushlangan bo'lsa (DB'ga ham yoziladi)
        await pool.aclose()                # barcha kurigram Client'larni yopadi
    """

    def __init__(self, tenant_id: int) -> None:
        self.tenant_id = tenant_id
        self._slots: list[_Slot] = []
        self._index = 0
        self._lock = asyncio.Lock()
        self._loaded = False

    # ─────────────────────────── yuklash ───────────────────────────
    async def load(self, *, force: bool = False) -> int:
        """Tenant'ning faol USERBOT sessiyalarini DB'dan (lazy) yuklaydi.

        `force=True` bo'lmasa, faqat bir marta yuklaydi. Yangi qo'shilgan
        sessiyalarni olish uchun `force=True` bilan qayta chaqirish mumkin.
        Returns: yuklangan faol slot'lar soni.
        """
        async with self._lock:
            if self._loaded and not force:
                return sum(1 for s in self._slots if s.is_active)

            rows: list[tuple[int, str]] = []
            async with session_scope() as session:
                repo = TenantBotRepo(session, tenant_id=self.tenant_id)
                bots = await repo.find(TenantBotRepo.model.kind == BotKind.USERBOT)
                for bot in bots:
                    if not bot.is_active:
                        continue
                    session_string = TenantBotRepo.reveal_session(bot)
                    if session_string:
                        rows.append((bot.id, session_string))

            # Mavjud (allaqachon yaratilgan) Client'larni qayta ishlatish uchun
            # eski slot'larni bot_id bo'yicha indekslaymiz.
            existing = {s.bot_id: s for s in self._slots}
            new_slots: list[_Slot] = []
            for bot_id, session_string in rows:
                prev = existing.get(bot_id)
                if prev is not None:
                    prev.session_string = session_string
                    prev.is_active = True
                    new_slots.append(prev)
                else:
                    new_slots.append(_Slot(bot_id=bot_id, session_string=session_string))

            self._slots = new_slots
            self._index = 0
            self._loaded = True
            return len(self._slots)

    # ─────────────────────────── acquire ───────────────────────────
    async def acquire(self) -> tuple[Client, int]:
        """Navbatdagi mavjud (faol va FloodWait'da bo'lmagan) sessiyani beradi.

        Round-robin: har chaqiruvda keyingi slot'dan boshlab birinchi mavjudini
        tanlaydi. Kurigram Client lazy yaratiladi va slot'da keshlanadi.

        Raises:
            SessionPoolError: yuklanmagan / mavjud sessiya yo'q / kurigram yo'q.
        """
        async with self._lock:
            if not self._loaded:
                raise SessionPoolError("pool yuklanmagan — avval `await pool.load()` chaqiring")
            if not self._slots:
                raise SessionPoolError(f"tenant {self.tenant_id} uchun faol userbot sessiyasi yo'q")

            now = time.monotonic()
            slot = self._next_available(now=now)
            if slot is None:
                raise SessionPoolError(
                    "barcha sessiyalar band (FloodWait) yoki faolsiz — keyinroq urinib ko'ring"
                )

            if slot.client is None:
                slot.client = self._build_client(slot)
            return slot.client, slot.bot_id

    def _next_available(self, *, now: float) -> _Slot | None:
        """Round-robin kursoridan boshlab birinchi mavjud slot'ni topadi."""
        n = len(self._slots)
        for offset in range(n):
            idx = (self._index + offset) % n
            slot = self._slots[idx]
            if slot.available(now=now):
                self._index = (idx + 1) % n
                return slot
        return None

    def _build_client(self, slot: _Slot) -> Client:
        """Kurigram Client'ni LAZY yaratadi (faqat shu yerda import qilinadi)."""
        try:
            # kurigram `pyrogram` nomi bilan import qilinadi; Client'ni explicit eksport qilmaydi.
            from pyrogram import Client  # type: ignore[attr-defined]
        except ImportError as exc:  # pragma: no cover - muhitga bog'liq
            raise SessionPoolError(
                "kurigram o'rnatilmagan — userbot sessiya pool ishlamaydi (`pip install Kurigram`)"
            ) from exc

        settings = get_settings()
        return Client(
            name=f"tenant{self.tenant_id}_bot{slot.bot_id}",
            api_id=settings.api_id,
            api_hash=settings.api_hash,
            session_string=slot.session_string,
            in_memory=True,
            no_updates=True,
        )

    # ─────────────────────────── belgilash ───────────────────────────
    def mark_flood_wait(self, bot_id: int, seconds: float) -> None:
        """Sessiyani `seconds` davomida cooldown'ga qo'yadi (FloodWait-aware navbat)."""
        slot = self._find(bot_id)
        if slot is not None:
            slot.flood_until = time.monotonic() + max(0.0, seconds)

    def mark_banned(self, bot_id: int) -> None:
        """Sessiyani xotirada faolsizlantiradi (sinxron — acquire ham sinxron lock'da)."""
        slot = self._find(bot_id)
        if slot is not None:
            slot.is_active = False
            slot.flood_until = 0.0

    async def deactivate(self, bot_id: int) -> None:
        """Sessiyani faolsizlantiradi VA DB'da `is_active=False` qiladi (tenant-scoped)."""
        self.mark_banned(bot_id)
        async with session_scope() as session:
            repo = TenantBotRepo(session, tenant_id=self.tenant_id)
            bot = await repo.get(bot_id)
            if bot is not None:
                bot.is_active = False
                await session.flush()

    def _find(self, bot_id: int) -> _Slot | None:
        for slot in self._slots:
            if slot.bot_id == bot_id:
                return slot
        return None

    # ─────────────────────────── holat / yopish ───────────────────────────
    @property
    def active_count(self) -> int:
        now = time.monotonic()
        return sum(1 for s in self._slots if s.available(now=now))

    @property
    def total_count(self) -> int:
        return len(self._slots)

    async def aclose(self) -> None:
        """Yaratilgan barcha kurigram Client'larni to'xtatadi (agar ishga tushgan bo'lsa)."""
        async with self._lock:
            for slot in self._slots:
                client = slot.client
                if client is None:
                    continue
                try:
                    if client.is_connected:
                        await client.stop()
                except Exception:  # yopishda har qanday xato yutiladi (best-effort)
                    pass
                finally:
                    slot.client = None
