"""Saved Messages rozilik-buyruqlari: ``.add`` / ``.remove`` / ``.list`` / ``.status``.

Userbot egasi o'zining "Saved Messages" (chat ``me``) ga matn yozadi va shu orqali
kuzatuv targetlarini boshqaradi. Bu modul:

- buyruqni tahlil/validatsiya qiladi (toza, kurigram'siz funksiyalar),
- ``.add`` da targetni rozilik attestatsiyasi bilan (``consent_attested=True``)
  :class:`MonitorTargetRepo` ga yozadi va ``AuditLog`` ga audit qoldiradi,
- ``.remove`` da targetni ``INACTIVE`` qiladi (id/username dublikatlarini ham),
- ``.list`` / ``.status`` da holatni qaytaradi.

Reuse: project01/osint_bot/userbot_listener.py + core/story_commands.py.
Eski global-sqlite mantiq tenant-scoped, async va DB-agnostik qilib qayta yozilgan.

Dizayn qoidalari:
- Import paytida HECH QANDAY tarmoq/DB/Telegram chaqiruvi YO'Q.
- kurigram OG'IR/UNTYPED — handler'da faqat ``Any`` orqali ishlatamiz, modul-darajada
  import qilmaymiz. Buyruq tahlili kurigram'siz, sof Python.
"""

from __future__ import annotations

import importlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Literal, get_args

from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.sessions import (
    MonitorStatus,
    MonitorTargetRepo,
)
from tgplatform.shared.observability.context_kurigram import log_context
from tgplatform.shared.tenancy.context import TenantContext
from tgplatform.shared.tenancy.models import AuditLog

if TYPE_CHECKING:
    # Faqat tip-tekshiruvda; runtime'da pyrogram import qilinmaydi (untyped/optional).
    from pyrogram.types import Message

__all__ = [
    "ConsentCommandHandler",
    "ParsedCommand",
    "TargetRef",
    "parse_command",
    "parse_target_arg",
    "register_consent_handlers",
    "validate_command",
]

CommandName = Literal["add", "remove", "list", "status"]
_COMMAND_NAMES: dict[str, CommandName] = {name: name for name in get_args(CommandName)}

#: ``.<cmd> [arg]`` — case-insensitive, faqat to'rt buyruq.
COMMAND_RE = re.compile(r"^\.(add|remove|list|status)(?:\s+(.+))?$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ParsedCommand:
    command: CommandName
    raw_arg: str | None = None


@dataclass(frozen=True, slots=True)
class TargetRef:
    """Kanonik target — ``id:<id>`` kaliti afzal (split-brain bug oldini oladi)."""

    target_key: str
    target_id: int | None
    target_username: str | None
    lookup: str | int


# ───────────────────────────── tahlil (sof) ─────────────────────────────
def parse_command(text: str) -> ParsedCommand | None:
    """Bitta qatordan buyruqni tahlil qiladi; mos kelmasa ``None``."""
    match = COMMAND_RE.match((text or "").strip())
    if not match:
        return None
    command = _COMMAND_NAMES[match.group(1).lower()]  # COMMAND_RE admits only these four
    raw_arg = match.group(2)
    if raw_arg is not None:
        raw_arg = raw_arg.strip() or None
    return ParsedCommand(command=command, raw_arg=raw_arg)


def parse_target_arg(arg: str) -> TargetRef:
    """``@username`` yoki raqamli ``user_id`` ni dastlabki ``TargetRef`` ga aylantiradi."""
    arg = arg.strip()
    if arg.startswith("@"):
        username = arg.lstrip("@").lower()
        if not username:
            raise ValueError("Bo'sh username.")
        return TargetRef(
            target_key=f"username:{username}",
            target_id=None,
            target_username=username,
            lookup=username,
        )
    if arg.isdigit():
        target_id = int(arg)
        return TargetRef(
            target_key=f"id:{target_id}",
            target_id=target_id,
            target_username=None,
            lookup=target_id,
        )
    raise ValueError("Target `@username` yoki raqamli `user_id` bo'lishi kerak.")


def validate_command(parsed: ParsedCommand) -> str | None:
    """Buyruqni tekshiradi; xato bo'lsa foydalanuvchiga matn, aks holda ``None``."""
    if parsed.command in ("add", "remove", "status"):
        if not parsed.raw_arg:
            return f"`.{parsed.command}` uchun target kerak. Masalan: `.{parsed.command} @username`"
        try:
            parse_target_arg(parsed.raw_arg)
        except ValueError as exc:
            return str(exc)
    return None


# ───────────────────────────── handler ─────────────────────────────
class ConsentCommandHandler:
    """Rozilik-buyruqlarini tenant-scoped repolarga bog'lovchi handler.

    kurigram ``Client``/``Message`` ``Any`` sifatida qabul qilinadi: kutubxona
    untyped va lazy ishlatiladi (modul import paytida ulanish bo'lmaydi).
    """

    def __init__(self, ctx: TenantContext) -> None:
        self.ctx = ctx

    # ── target'ni Telegram orqali kanonlashtirish ──
    async def resolve_target(self, client: Any, raw_arg: str) -> TargetRef:
        """Telegram orqali ID/username ni birlashtirib kanonik ``id:<id>`` qaytaradi."""
        parsed = parse_target_arg(raw_arg)
        user = await client.get_users(parsed.lookup)
        username = (getattr(user, "username", None) or "").lower() or None
        return TargetRef(
            target_key=f"id:{user.id}",
            target_id=int(user.id),
            target_username=username,
            lookup=int(user.id),
        )

    # ── audit ──
    async def _audit(self, session: Any, action: str, payload: dict[str, Any]) -> None:
        session.add(
            AuditLog(
                tenant_id=self.ctx.tenant_id,
                actor_id=self.ctx.user_id,
                action=action,
                payload=payload,
            )
        )

    # ── buyruqlar ──
    async def cmd_add(self, target: TargetRef) -> str:
        """Targetni rozilik attestatsiyasi bilan qo'shadi (idempotent)."""
        label = _label(target)
        async with session_scope() as session:
            repo = MonitorTargetRepo(session, tenant_id=self.ctx.tenant_id)
            existing = await repo.get_by_key(target.target_key)
            now = datetime.now(UTC)
            if existing is None:
                await repo.add_target(
                    target_key=target.target_key,
                    target_id=target.target_id,
                    target_username=target.target_username,
                    added_by=self.ctx.user_id,
                    consent_attested=True,
                    attested_at=now,
                )
            else:
                existing.status = MonitorStatus.ACTIVE
                existing.consent_attested = True
                existing.attested_at = now
                if target.target_id is not None:
                    existing.target_id = target.target_id
                if target.target_username is not None:
                    existing.target_username = target.target_username
                await session.flush()
            await self._audit(
                session,
                "userbot.monitor.add",
                {"target_key": target.target_key, "consent_attested": True},
            )
        return f"✅ {label} kuzatuv ro'yxatiga qo'shildi (rozilik tasdiqlandi)."

    async def cmd_remove(self, target: TargetRef) -> str:
        """Target va uning id/username dublikatlarini ``INACTIVE`` qiladi."""
        keys = _alias_keys(target)
        async with session_scope() as session:
            repo = MonitorTargetRepo(session, tenant_id=self.ctx.tenant_id)
            removed = 0
            for key in keys:
                row = await repo.get_by_key(key)
                if row is not None and row.status == MonitorStatus.ACTIVE:
                    row.status = MonitorStatus.INACTIVE
                    removed += 1
            if removed:
                await session.flush()
                await self._audit(
                    session,
                    "userbot.monitor.remove",
                    {"target_key": target.target_key, "removed": removed},
                )
        if not removed:
            return "❌ Target topilmadi yoki allaqachon o'chirilgan."
        return f"✅ {_label(target)} kuzatuvdan olib tashlandi ({removed} ta yozuv)."

    async def cmd_list(self) -> str:
        async with session_scope() as session:
            repo = MonitorTargetRepo(session, tenant_id=self.ctx.tenant_id)
            targets = await repo.list_active()
        if not targets:
            return "📭 Faol targetlar yo'q."
        lines = ["📋 Faol targetlar:"]
        for item in targets:
            label = f"@{item.target_username}" if item.target_username else str(item.target_id)
            lines.append(f"• {label} ({item.target_key})")
        return "\n".join(lines)

    async def cmd_status(self, target: TargetRef) -> str:
        from tgplatform.shared.models.sessions import MonitorStateRepo

        async with session_scope() as session:
            target_repo = MonitorTargetRepo(session, tenant_id=self.ctx.tenant_id)
            row = await target_repo.get_by_key(target.target_key)
            if row is None:
                return "❌ Target topilmadi."
            state_repo = MonitorStateRepo(session, tenant_id=self.ctx.tenant_id)
            state = await state_repo.get_by_key(target.target_key)
        label = f"@{row.target_username}" if row.target_username else str(row.target_id)
        thread = state.message_thread_id if state else None
        last_story = state.last_story_id if state else 0
        return (
            f"📊 {label}\n"
            f"Status: {row.status.value}\n"
            f"Rozilik: {'ha' if row.consent_attested else 'yo`q'}\n"
            f"Topic thread: {thread if thread is not None else '—'}\n"
            f"Last story id: {last_story}"
        )

    # ── bitta qator buyruqni to'liq qayta ishlash ──
    async def handle_line(self, client: Any, line: str) -> str | None:
        """Bitta matn qatorini qayta ishlaydi; buyruq bo'lmasa ``None``."""
        parsed = parse_command(line)
        if parsed is None:
            return None

        error = validate_command(parsed)
        if error:
            return f"❌ {error}"

        if parsed.command == "list":
            return await self.cmd_list()

        if not (parsed.raw_arg is not None):
            raise RuntimeError("internal invariant violated")
        try:
            target = await self.resolve_target(client, parsed.raw_arg)
        except Exception as exc:  # kurigram istalgan xato turini ko'taradi
            return f"❌ Target topilmadi: {exc}"

        if parsed.command == "add":
            return await self.cmd_add(target)
        if parsed.command == "remove":
            return await self.cmd_remove(target)
        return await self.cmd_status(target)

    async def on_saved_message(self, client: Any, message: Message) -> None:
        """Saved Messages handler: har qatordagi buyruqlarga javob yozadi."""
        text: str = getattr(message, "text", None) or ""
        for raw in text.splitlines():
            line = raw.strip()
            if not line or parse_command(line) is None:
                continue
            try:
                reply = await self.handle_line(client, line)
            except Exception as exc:  # handler hech qachon listener'ni o'ldirmasin
                reply = f"❌ Ichki xato: {exc}"
            if reply is not None:
                await message.reply_text(reply)


def _label(target: TargetRef) -> str:
    return f"@{target.target_username}" if target.target_username else str(target.target_id)


def _alias_keys(target: TargetRef) -> list[str]:
    """``target_key`` + ``id:``/``username:`` dublikat kalitlari (tartib saqlangan)."""
    keys = [target.target_key]
    if target.target_id is not None:
        keys.append(f"id:{target.target_id}")
    if target.target_username:
        keys.append(f"username:{target.target_username.lower()}")
    # Tartibni saqlab dublikatlarni olib tashlaymiz.
    return list(dict.fromkeys(keys))


def register_consent_handlers(app: Any, ctx: TenantContext) -> ConsentCommandHandler:
    """kurigram ``Client`` ga Saved Messages buyruq-handlerini ulaydi.

    Faqat ``register_*`` chaqirilganda (worker ``main()`` ichida) filtr quriladi;
    modul import paytida pyrogram/kurigram import qilinmaydi.

    Returns:
        Tashqi loop (story monitor) ham ishlatishi mumkin bo'lgan handler.
    """
    # pyrogram untyped/lazy — `Any` orqali ishlatamiz (modul-darajada import yo'q).
    filters: Any = importlib.import_module("pyrogram").filters
    handlers: Any = importlib.import_module("pyrogram.handlers")

    handler = ConsentCommandHandler(ctx)

    @log_context
    async def _handle(client: Any, message: Any) -> None:
        await handler.on_saved_message(client, message)

    app.add_handler(
        handlers.MessageHandler(_handle, filters.chat("me") & filters.text & ~filters.service)
    )
    return handler
