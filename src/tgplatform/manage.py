"""Boshqaruv CLI — bootstrap va tenant/bot/userbot ulash.

Buyruqlar:
    migrate         faqat schema (alembic upgrade head, tenant/bot yo'q)
    reset-db        bazani to'liq tozalash (alembic downgrade base → upgrade head)
    create-tenant   yangi tenant + owner yaratadi
    add-bot         BotFather tokenini ulaydi (getMe → bot_user_id, shifrlangan saqlash)
    userbot-login     interaktiv login (telefon/kod/2FA) → session shifrlangan
    userbot-login-qr  QR kod bilan login (Settings → Active Sessions → Scan QR)
    add-channel     tenant'ga kanal qo'shadi (kontent yuborish uchun)
    list            tenant va botlar ro'yxati

Misol:
    uv run python -m tgplatform.manage create-tenant --slug uzdev --name UzDev --owner-id 123
    uv run python -m tgplatform.manage add-bot --tenant uzdev --token 123:ABC...
    uv run python -m tgplatform.manage userbot-login --tenant uzdev
    uv run python -m tgplatform.manage add-channel --tenant uzdev --chat-id -1001 --title Kanal
    uv run python -m tgplatform.manage list

Sirlar (bot token, session) DB'da Fernet bilan shifrlanadi. API_ID/API_HASH va
ANTHROPIC_API_KEY .env'dan o'qiladi.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import shutil
from pathlib import Path
from typing import Any

import sqlalchemy as sa

from tgplatform.modules.userbot.infrastructure.local_store import (
    clear_login_state,
    list_accounts,
    phone_digits,
    read_login_state,
    session_path,
    write_login_state,
)
from tgplatform.modules.userbot.infrastructure.local_store import (
    save_session as save_local_session,
)
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.models.content import ChannelRepo
from tgplatform.shared.tenancy import BotKind, TenantBotRepo, TenantRepo
from tgplatform.shared.tenancy.models import Tenant, TenantBot


def _alembic_reset() -> None:
    """Barcha jadvallarni o'chirib, migratsiyalarni qayta ishga tushiradi."""
    import subprocess
    import sys

    from tgplatform.shared.db.bootstrap import ensure_schema

    root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=root,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"alembic downgrade base failed (exit {proc.returncode})")
    ensure_schema()


async def cmd_migrate(_args: argparse.Namespace) -> None:
    """Faqat schema — alembic upgrade head (tenant/bot yaratmaydi)."""
    from tgplatform.shared.db.bootstrap import ensure_schema

    ensure_schema()
    print("✅ Schema tayyor (alembic upgrade head). Tenant/bot — qo'lda bootstrap yoki add-bot.")


async def cmd_reset_db(args: argparse.Namespace) -> None:
    """Bazani to'liq tozalash; ixtiyoriy `--bootstrap` platform tenant + bot."""
    probe_dir = Path("data/telegram_probe")
    if probe_dir.is_dir():
        shutil.rmtree(probe_dir)
        print(f"🗑  {probe_dir}/ tozalandi.")

    last_update = Path("data/last_update.json")
    if last_update.is_file():
        last_update.unlink()
        print(f"🗑  {last_update} o'chirildi.")

    print("🔄 Alembic: downgrade base → upgrade head …")
    _alembic_reset()
    print("✅ Baza to'liq tozalandi (bo'sh sxema).")

    if not args.bootstrap:
        return

    settings = get_settings()
    token = settings.master_bot_token.strip()
    if not token:
        print("⚠️  MASTER_BOT_TOKEN .env'da yo'q — bootstrap o'tkazib yuborildi.")
        return

    from aiogram import Bot

    bot = Bot(token=token)
    try:
        me = await bot.get_me()
    finally:
        await bot.session.close()

    from tgplatform.modules.platform_setup.application.setup_mode import (
        DEFAULT_PLATFORM_NAME,
        DEFAULT_PLATFORM_SLUG,
    )

    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant = await repo.create_tenant(
            slug=DEFAULT_PLATFORM_SLUG,
            name=DEFAULT_PLATFORM_NAME,
            owner_telegram_id=args.owner_id,
            owner_username=None,
        )
        bot_repo = TenantBotRepo(session, tenant_id=tenant.id)
        await bot_repo.add_bot(kind=BotKind.BOT, bot_token=token, bot_user_id=me.id)
        tenant_id = tenant.id

    print(
        f"✅ Bootstrap: tenant slug={DEFAULT_PLATFORM_SLUG} id={tenant_id}, "
        f"bot=@{me.username} (id={me.id})"
    )


async def cmd_create_tenant(args: argparse.Namespace) -> None:
    async with session_scope() as session:
        repo = TenantRepo(session)
        if await repo.get_by_slug(args.slug) is not None:
            print(f"❌ '{args.slug}' tenant allaqachon mavjud.")
            return
        tenant = await repo.create_tenant(
            slug=args.slug,
            name=args.name,
            owner_telegram_id=args.owner_id,
            owner_username=args.owner_username,
        )
        print(f"✅ Tenant yaratildi: id={tenant.id} slug={tenant.slug} owner={args.owner_id}")


async def _resolve_tenant_id(session: Any, slug: str) -> int | None:
    repo = TenantRepo(session)
    tenant = await repo.get_by_slug(slug)
    return tenant.id if tenant else None


async def cmd_add_bot(args: argparse.Namespace) -> None:
    # Token tekshiruvi + bot_user_id (getMe orqali). Middleware update'ni shu
    # bot_user_id bo'yicha tenant'ga ulaydi.
    from aiogram import Bot

    bot = Bot(token=args.token)
    try:
        me = await bot.get_me()
    finally:
        await bot.session.close()
    print(f"🤖 getMe: @{me.username} (id={me.id})")

    async with session_scope() as session:
        tenant_id = await _resolve_tenant_id(session, args.tenant)
        if tenant_id is None:
            print(f"❌ '{args.tenant}' tenant topilmadi — avval create-tenant.")
            return
        repo = TenantBotRepo(session, tenant_id=tenant_id)
        await repo.add_bot(kind=BotKind.BOT, bot_token=args.token, bot_user_id=me.id)
        print(f"✅ Bot ulandi: tenant={args.tenant} bot=@{me.username} (shifrlangan saqlandi)")


async def _persist_userbot_session(
    *,
    phone: str | None,
    session_string: str,
    me: Any,
    tenant_slug: str,
) -> None:
    """DB (shifrlangan) + ixtiyoriy lokal plaintext multi-account."""
    settings = get_settings()
    async with session_scope() as session:
        tenant_id = await _resolve_tenant_id(session, tenant_slug)
        if tenant_id is None:
            raise RuntimeError(f"'{tenant_slug}' tenant topilmadi.")
        repo = TenantBotRepo(session, tenant_id=tenant_id)
        await repo.add_bot(kind=BotKind.USERBOT, session_string=session_string, bot_user_id=me.id)

    if settings.userbot_store_plaintext and phone:
        path = save_local_session(
            phone=phone,
            session_string=session_string,
            telegram_id=int(me.id),
            username=getattr(me, "username", None),
            first_name=getattr(me, "first_name", None),
            tenant_slug=tenant_slug,
        )
        print(f"📁 Lokal plaintext session: {path}")


def _phone_for_store(me: Any, fallback: str | None) -> str | None:
    raw = getattr(me, "phone_number", None) or fallback
    if not raw:
        return None
    digits = phone_digits(str(raw))
    return f"+{digits}" if digits else None


async def cmd_userbot_login(args: argparse.Namespace) -> None:
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        print("❌ API_ID/API_HASH .env'da yo'q — my.telegram.org dan oling.")
        return

    # kurigram lazy import (untyped → Any). Interaktiv login konsolдa so'raydi.
    client_mod: Any = importlib.import_module("pyrogram")
    client = client_mod.Client(
        name="tgp_userbot_login",
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        in_memory=True,
    )
    print("📲 Telegram login — telefon raqam, kod va (kerak bo'lsa) 2FA so'raladi...")
    await client.start()
    me = await client.get_me()
    session_string: str = await client.export_session_string()
    phone = _phone_for_store(me, args.phone)
    await client.stop()
    print(f"✅ Kirildi: {me.first_name} (id={me.id}, phone={phone})")

    await _persist_userbot_session(
        phone=phone,
        session_string=session_string,
        me=me,
        tenant_slug=args.tenant,
    )
    print(f"✅ Userbot sessiyasi ulandi: tenant={args.tenant}")


async def cmd_userbot_login_qr(args: argparse.Namespace) -> None:
    """QR kod bilan userbot login — telefon raqam/kod kerak emas."""
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        print("❌ API_ID/API_HASH .env'da yo'q — my.telegram.org dan oling.")
        return

    try:
        importlib.import_module("qrcode")
    except ImportError:
        print("❌ QR uchun `qrcode` paketi kerak: pip install qrcode")
        return

    pyrogram: Any = importlib.import_module("pyrogram")
    client = pyrogram.Client(
        name="tgp_userbot_login_qr",
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        in_memory=True,
    )
    if args.password:
        client.password = args.password

    print(
        "📷 QR login — telefoningizda:\n"
        "   Settings → Privacy and Security → Active Sessions → Scan QR Code\n"
        "   (+996 akkaunt bilan skaner qiling)\n"
    )
    await client.connect()
    try:
        me = await client.authorize_qr(except_ids=args.except_id or [])
        session_string: str = await client.export_session_string()
    except Exception:
        await client.disconnect()
        raise
    else:
        await client.disconnect()

    phone = _phone_for_store(me, args.phone)
    print(f"✅ Kirildi: {me.first_name} (id={me.id}, phone={phone})")

    await _persist_userbot_session(
        phone=phone,
        session_string=session_string,
        me=me,
        tenant_slug=args.tenant,
    )
    print(f"✅ Userbot sessiyasi ulandi: tenant={args.tenant}")


async def cmd_add_channel(args: argparse.Namespace) -> None:
    async with session_scope() as session:
        tenant_id = await _resolve_tenant_id(session, args.tenant)
        if tenant_id is None:
            print(f"❌ '{args.tenant}' tenant topilmadi.")
            return
        repo = ChannelRepo(session, tenant_id=tenant_id)
        await repo.add(
            chat_id=args.chat_id,
            title=args.title,
            username=args.username,
            kind="channel",
            is_active=True,
        )
        print(f"✅ Kanal qo'shildi: {args.title} ({args.chat_id})")


async def cmd_list(args: argparse.Namespace) -> None:
    async with session_scope() as session:
        tenants = (await session.execute(sa.select(Tenant))).scalars().all()
        if not tenants:
            print("📭 Tenant yo'q.")
            return
        for t in tenants:
            print(f"• [{t.id}] {t.slug} — {t.name} ({t.status})")
            bots = (
                (await session.execute(sa.select(TenantBot).where(TenantBot.tenant_id == t.id)))
                .scalars()
                .all()
            )
            for b in bots:
                flag = "faol" if b.is_active else "nofaol"
                print(f"    - {b.kind} (bot_user_id={b.bot_user_id}, {flag})")


_LOGIN_WORKDIR = "data/userbots"


async def cmd_userbot_send_code(args: argparse.Namespace) -> None:
    """Headless login 1-bosqich: telefonga tasdiqlash kodi yuboradi."""
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        print("❌ API_ID/API_HASH .env'da yo'q.")
        return
    pyrogram: Any = importlib.import_module("pyrogram")
    from tgplatform.modules.userbot.infrastructure.local_store import ensure_dir

    ensure_dir()
    session_name = f"login_{phone_digits(args.phone)}"
    app = pyrogram.Client(
        session_name,
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        workdir=_LOGIN_WORKDIR,
    )
    await app.connect()
    sent = await app.send_code(args.phone)
    await app.disconnect()
    write_login_state(args.phone, phone_code_hash=sent.phone_code_hash)
    print(f"✅ Tasdiqlash kodi yuborildi: {args.phone} (Telegram'ingizni tekshiring).")
    print(f"   Keyin: userbot-sign-in --tenant platform --phone {args.phone!r} --code KOD")


async def cmd_userbot_sign_in(args: argparse.Namespace) -> None:
    """Headless login 2-bosqich: kod (+ 2FA) bilan kiradi."""
    settings = get_settings()
    pyrogram: Any = importlib.import_module("pyrogram")
    errors: Any = importlib.import_module("pyrogram.errors")
    from tgplatform.modules.userbot.infrastructure.local_store import ensure_dir

    ensure_dir()
    state = read_login_state(args.phone)
    if state is None:
        print(f"❌ Avval `userbot-send-code --phone {args.phone!r}` ishlating.")
        return

    session_name = f"login_{phone_digits(args.phone)}"
    app = pyrogram.Client(
        session_name,
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        workdir=_LOGIN_WORKDIR,
    )
    await app.connect()
    try:
        await app.sign_in(state["phone"], state["hash"], args.code)
    except errors.SessionPasswordNeeded:
        if not args.password:
            await app.disconnect()
            print("❌ 2FA parol kerak: --password bilan qayta urining.")
            return
        await app.check_password(args.password)
    me = await app.get_me()
    session_string: str = await app.export_session_string()
    await app.disconnect()

    await _persist_userbot_session(
        phone=args.phone,
        session_string=session_string,
        me=me,
        tenant_slug=args.tenant,
    )

    clear_login_state(args.phone)
    legacy = Path(_LOGIN_WORKDIR) / f"{session_name}.session"
    legacy.unlink(missing_ok=True)
    print(f"✅ Userbot ulandi: {me.first_name} (id={me.id}) — {args.phone}")


async def cmd_userbot_login_daemon(args: argparse.Namespace) -> None:
    """Bitta uzluksiz ulanishda login (PHONE_CODE_EXPIRED'ni oldini oladi).

    Ulanadi → kod yuboradi → `data/_login_code.txt` faylida kodni kutadi (orkestrator
    yozadi) → o'sha ulanishda kiradi (2FA --password) → sessiyani shifrlab saqlaydi.
    """
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        print("API_ID/API_HASH .env'da yo'q.", flush=True)
        return
    pyrogram: Any = importlib.import_module("pyrogram")
    errors: Any = importlib.import_module("pyrogram.errors")
    code_file = Path("data/_login_code.txt")
    code_file.unlink(missing_ok=True)

    app = pyrogram.Client(
        "tgp_login_daemon",
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        in_memory=True,
    )
    await app.connect()
    sent = await app.send_code(args.phone)
    print(f"CODE_SENT {args.phone}", flush=True)

    code = ""
    for _ in range(args.timeout):
        if code_file.exists():
            code = code_file.read_text(encoding="utf-8").strip()
            if code:
                break
        await asyncio.sleep(1)
    code_file.unlink(missing_ok=True)
    if not code:
        await app.disconnect()
        print("TIMEOUT: kod kelmadi", flush=True)
        return

    try:
        await app.sign_in(args.phone, sent.phone_code_hash, code)
    except errors.SessionPasswordNeeded:
        if not args.password:
            await app.disconnect()
            print("2FA parol kerak (--password).", flush=True)
            return
        await app.check_password(args.password)

    me = await app.get_me()
    session_string: str = await app.export_session_string()
    await app.disconnect()

    await _persist_userbot_session(
        phone=args.phone,
        session_string=session_string,
        me=me,
        tenant_slug=args.tenant,
    )
    print(f"DONE userbot ulandi: {me.first_name} (id={me.id}) — {args.phone}", flush=True)


async def cmd_userbot_list_local(args: argparse.Namespace) -> None:
    rows = list_accounts()
    if not rows:
        print("📭 Lokal userbot yo'q — data/userbots/ bo'sh.")
        return
    for row in rows:
        phone = row.get("phone", "?")
        path = session_path(str(phone))
        ok = "✅" if path.is_file() else "❌"
        print(
            f"{ok} {phone}  id={row.get('telegram_id')}  "
            f"@{row.get('username') or '-'}  tenant={row.get('tenant_slug') or '-'}"
        )
        print(f"    session: {path}")


async def cmd_sync_linked_accounts(args: argparse.Namespace) -> None:
    """data/linked_accounts/{owner}/ (+ ixtiyoriy data/userbots/) → DB."""
    from tgplatform.modules.linked_accounts.infrastructure import local_store as la_local
    from tgplatform.modules.linked_accounts.infrastructure.models import LinkMethod
    from tgplatform.modules.linked_accounts.infrastructure.repo import UserLinkedAccountRepo
    from tgplatform.modules.userbot.infrastructure import local_store as legacy_local

    owner_id = args.owner_id
    synced = 0

    async def _import_row(
        session: Any,
        *,
        linked_id: int,
        phone: str | None,
        ss: str,
        username: str | None,
        first_name: str | None,
        link_method: LinkMethod,
    ) -> bool:
        nonlocal synced
        repo = UserLinkedAccountRepo(session)
        acc = await repo.add_account(
            owner_telegram_id=owner_id,
            linked_telegram_id=linked_id,
            session_string=ss,
            phone=phone,
            username=username,
            first_name=first_name,
            link_method=link_method,
        )
        synced += 1
        print(f"✅ {acc.phone_masked or linked_id} → DB id={acc.id}")
        return True

    async with session_scope() as session:
        rows = la_local.list_owner_accounts(owner_id)
        if rows:
            print(f"📁 data/linked_accounts/{owner_id}/ ({len(rows)} ta)")
        for row in rows:
            lid = row.get("linked_telegram_id")
            phone = row.get("phone")
            if lid is None:
                continue
            ss = la_local.load_session_string(owner_id, linked_telegram_id=int(lid))
            if not ss:
                print(f"⏭  session fayl yo'q: linked_id={lid}")
                continue
            if not await _import_row(
                session,
                linked_id=int(lid),
                phone=str(phone) if phone else None,
                ss=ss,
                username=row.get("username"),
                first_name=row.get("first_name"),
                link_method=LinkMethod.SYNC,
            ):
                break

        if args.legacy_userbots:
            print("📁 data/userbots/ (legacy)")
            for row in legacy_local.list_accounts():
                phone = str(row.get("phone", ""))
                ss = legacy_local.load_session_string(phone)
                tid = row.get("telegram_id")
                if not ss or tid is None:
                    print(f"⏭  O'tkazib yuborildi: {phone}")
                    continue
                if not await _import_row(
                    session,
                    linked_id=int(tid),
                    phone=phone,
                    ss=ss,
                    username=row.get("username"),
                    first_name=row.get("first_name"),
                    link_method=LinkMethod.SYNC,
                ):
                    break

    print(f"📦 Sync tugadi: {synced} ta account → DB")


async def cmd_approve_signup(args: argparse.Namespace) -> None:
    """Pending signup'ni qo'lda tasdiqlaydi (admin yo'q vaziyatda foydali).

    Yangi Tenant ochadi, applicant'ni OWNER qiladi, default ref yaratadi va
    arizachi botga xabar oladi (uning active_tenant yangi tenant'ga ko'chadi).
    """
    from datetime import UTC, datetime

    from tgplatform.shared.models.refs import (
        DEFAULT_REF_SOURCE,
        REF_PREFIX,
        create_ref,
        set_active_tenant,
    )
    from tgplatform.shared.models.signup import SignupRequest, SignupStatus
    from tgplatform.shared.raw_api.telegram import call_raw
    from tgplatform.shared.templates import IndustryCode, get_template
    from tgplatform.shared.tenancy import AuditLog

    req_id: int = args.id
    bot_token: str | None = None
    new_tenant_id: int | None = None
    new_tenant_slug: str | None = None
    new_tenant_name: str | None = None
    ref_token: str | None = None
    applicant_id: int | None = None

    async with session_scope() as session:
        req = await session.get(SignupRequest, req_id)
        if req is None:
            print(f"❌ Signup #{req_id} topilmadi.")
            return
        if req.status != SignupStatus.PENDING:
            print(f"❌ Signup #{req_id} holati '{req.status}' — PENDING emas.")
            return

        platform_tid = req.tenant_id
        applicant_id = req.applicant_telegram_id

        # Yangi tenant yaratamiz
        import re

        base = re.sub(r"[^a-z0-9]+", "-", req.business_name.lower()).strip("-")[:40]
        slug = f"{base or 'ws'}-{req.id}"
        new_tenant = await TenantRepo(session).create_tenant(
            slug=slug,
            name=req.business_name,
            owner_telegram_id=applicant_id,
            owner_username=req.applicant_username,
        )
        new_tenant_id = new_tenant.id
        new_tenant_slug = new_tenant.slug
        new_tenant_name = new_tenant.name

        # Template applied
        industry_code = req.industry or IndustryCode.OTHER.value
        tmpl = get_template(industry_code)
        new_tenant.settings = {
            **new_tenant.settings,
            "industry": industry_code,
            "modules": list(tmpl.modules),
            "preset_source": "industry_template",
        }

        # Default ref
        default_ref = await create_ref(
            session,
            tenant_id=new_tenant.id,
            created_by=applicant_id,
            source=DEFAULT_REF_SOURCE,
        )
        ref_token = default_ref.token

        # Active tenant switch
        await set_active_tenant(session, telegram_id=applicant_id, tenant_id=new_tenant.id)

        # Yopish
        req.status = SignupStatus.APPROVED
        req.created_tenant_id = new_tenant.id
        req.updated_at = datetime.now(UTC)
        session.add(
            AuditLog(
                tenant_id=platform_tid,
                actor_id=0,  # CLI/system
                action="signup.approve_manual",
                payload={
                    "request_id": req.id,
                    "new_tenant_id": new_tenant.id,
                    "default_ref_token": ref_token,
                },
            )
        )

        # Bot tokenni topish — arizachiga xabar yuborish uchun
        bot_repo = TenantBotRepo(session, tenant_id=platform_tid)
        bots = await bot_repo.find(TenantBot.kind == BotKind.BOT)
        for b in bots:
            if b.is_active and b.bot_token_enc:
                bot_token = TenantBotRepo.reveal_token(b)
                break

    print(f"✅ Tenant '{new_tenant_name}' (id={new_tenant_id}, slug={new_tenant_slug}) yaratildi.")
    print(f"   Owner: telegram_id={applicant_id}")
    print(f"   Default ref: {REF_PREFIX}{ref_token}")

    if bot_token is None or applicant_id is None:
        print("⚠️ Bot tokeni topilmadi — arizachiga xabar yuborilmadi.")
        return

    # getMe orqali bot username olamiz
    me = await call_raw(bot_token, "getMe", {})
    bot_username = me.get("result", {}).get("username", "bot")
    ref_url = f"https://t.me/{bot_username}?start={REF_PREFIX}{ref_token}"
    body = (
        f"🎉 Tabriklaymiz! Workspace «{new_tenant_name}» tasdiqlandi va siz egasisiz.\n\n"
        f"🔗 Mijozlaringiz uchun default referral havola:\n{ref_url}\n\n"
        f"👉 Sozlash uchun /onboarding bossin."
    )
    await call_raw(
        bot_token,
        "sendMessage",
        {"chat_id": applicant_id, "text": body, "disable_web_page_preview": True},
    )
    print(f"📨 Arizachi ({applicant_id})ga xabar yuborildi.")


async def cmd_set_commands(args: argparse.Namespace) -> None:
    """Bot buyruqlar menyusini o'rnatadi — har core til + default fallback."""
    from tgplatform.presentation.bot.commands import build_commands_for_lang
    from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG
    from tgplatform.shared.raw_api.telegram import call_raw

    async with session_scope() as session:
        tenant_id = await _resolve_tenant_id(session, args.tenant)
        if tenant_id is None:
            print(f"'{args.tenant}' tenant topilmadi.")
            return
        repo = TenantBotRepo(session, tenant_id=tenant_id)
        bots = await repo.find(TenantBot.kind == BotKind.BOT)
        active = [b for b in bots if b.is_active and b.bot_token_enc]
        if not active:
            print("Faol bot topilmadi.")
            return
        token = TenantBotRepo.reveal_token(active[0])
    if not token:
        print("Bot tokeni ochilmadi.")
        return

    for lang in CORE_LANGS:
        commands = build_commands_for_lang(lang)
        await call_raw(token, "setMyCommands", {"commands": commands, "language_code": lang})
        print(f"  ✅ {lang}: {len(commands)} buyruq")

    default_commands = build_commands_for_lang(DEFAULT_LANG)
    await call_raw(token, "setMyCommands", {"commands": default_commands})
    print(f"✅ default (fallback={DEFAULT_LANG}): {len(default_commands)} buyruq")


async def cmd_sync_bot_profile(args: argparse.Namespace) -> None:
    """Bot tavsifi (setMyDescription) va inline placeholder yo'riqnomasi."""
    from aiogram import Bot

    from tgplatform.presentation.bot.bot_profile import sync_master_bot_profile
    from tgplatform.shared.i18n import t

    async with session_scope() as session:
        tenant_id = await _resolve_tenant_id(session, args.tenant)
        if tenant_id is None:
            print(f"'{args.tenant}' tenant topilmadi.")
            return
        repo = TenantBotRepo(session, tenant_id=tenant_id)
        bots = await repo.find(TenantBot.kind == BotKind.BOT)
        active = [b for b in bots if b.is_active and b.bot_token_enc]
        if not active:
            print("Faol bot topilmadi.")
            return
        token = TenantBotRepo.reveal_token(active[0])
    if not token:
        print("Bot tokeni ochilmadi.")
        return
    bot = Bot(token=token)
    try:
        await sync_master_bot_profile(bot)
        print("✅ Bot profil matnlari yangilandi (uz/ru/en/tg).")
        print(f"ℹ️  Inline placeholder: {t('bot.profile.inline_placeholder_hint', 'uz')}")
    finally:
        await bot.session.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tgplatform.manage", description="tgplatform boshqaruv CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("migrate", help="faqat schema (alembic upgrade head)")
    p.set_defaults(func=cmd_migrate)

    p = sub.add_parser("reset-db", help="bazani to'liq tozalash")
    p.add_argument(
        "--bootstrap",
        action="store_true",
        help="platform tenant + MASTER_BOT_TOKEN (.env) ni qayta ulash",
    )
    p.add_argument(
        "--owner-id",
        type=int,
        default=0,
        help="bootstrap tenant owner telegram_id (default: 0)",
    )
    p.set_defaults(func=cmd_reset_db)

    p = sub.add_parser("create-tenant", help="yangi tenant + owner")
    p.add_argument("--slug", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--owner-id", type=int, required=True)
    p.add_argument("--owner-username", default=None)
    p.set_defaults(func=cmd_create_tenant)

    p = sub.add_parser("add-bot", help="BotFather tokenini ulash")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--token", required=True)
    p.set_defaults(func=cmd_add_bot)

    p = sub.add_parser("userbot-login", help="interaktiv login (telefon/kod/2FA)")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--phone", default=None, help="ixtiyoriy — lokal fayl nomi uchun")
    p.set_defaults(func=cmd_userbot_login)

    p = sub.add_parser("userbot-login-qr", help="QR kod bilan login")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--phone", default=None, help="ixtiyoriy — lokal fayl nomi (masalan +996...)")
    p.add_argument("--password", default=None, help="2FA cloud parol")
    p.add_argument(
        "--except-id",
        type=int,
        action="append",
        default=None,
        help="QR skanerda chiqarib tashlanadigan session id (takrorlanishi mumkin)",
    )
    p.set_defaults(func=cmd_userbot_login_qr)

    p = sub.add_parser("userbot-send-code", help="login: telefonga kod yuborish")
    p.add_argument("--phone", required=True)
    p.set_defaults(func=cmd_userbot_send_code)

    p = sub.add_parser("userbot-sign-in", help="login: kod + 2FA bilan kirish")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--phone", required=True, help="telefon (+998...)")
    p.add_argument("--code", required=True)
    p.add_argument("--password", default=None)
    p.set_defaults(func=cmd_userbot_sign_in)

    p = sub.add_parser("userbot-list-local", help="data/userbots/ plaintext sessionlar")
    p.set_defaults(func=cmd_userbot_list_local)

    p = sub.add_parser(
        "sync-linked-accounts",
        help="data/linked_accounts/{owner}/ → DB (reset-db dan keyin)",
    )
    p.add_argument("--owner-id", type=int, required=True, help="owner telegram_id")
    p.add_argument(
        "--legacy-userbots",
        action="store_true",
        help="qo'shimcha: eski data/userbots/ dan ham import",
    )
    p.set_defaults(func=cmd_sync_linked_accounts)

    p = sub.add_parser("userbot-login-daemon", help="login: bitta ulanishda (kod fayl orqali)")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--phone", required=True)
    p.add_argument("--password", default=None)
    p.add_argument("--timeout", type=int, default=300)
    p.set_defaults(func=cmd_userbot_login_daemon)

    p = sub.add_parser("set-commands", help="bot buyruqlar menyusini o'rnatish")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.set_defaults(func=cmd_set_commands)

    p = sub.add_parser("sync-bot-profile", help="bot tavsifi + inline placeholder yo'riqnomasi")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.set_defaults(func=cmd_sync_bot_profile)

    p = sub.add_parser("approve-signup", help="pending signup'ni qo'lda tasdiqlash")
    p.add_argument("--id", type=int, required=True, help="signup_requests.id")
    p.set_defaults(func=cmd_approve_signup)

    p = sub.add_parser("add-channel", help="tenant'ga kanal qo'shish")
    p.add_argument("--tenant", required=True, help="tenant slug")
    p.add_argument("--chat-id", type=int, required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--username", default=None)
    p.set_defaults(func=cmd_add_channel)

    p = sub.add_parser("list", help="tenant va botlar ro'yxati")
    p.set_defaults(func=cmd_list)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    init_engine(get_settings().database_url)
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
