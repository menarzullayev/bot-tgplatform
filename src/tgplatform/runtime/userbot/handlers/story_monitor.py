"""Rozilik bergan targetlarning storylarini sync qiluvchi loop.

Har target uchun:

1. ``stories.GetPeerStories`` raw chaqiruvi bilan faol story ID'larni oladi,
2. ``MonitorState.last_story_id`` dan keyingi YANGI story'larni ajratadi,
3. forum topic (thread) tayyorlaydi (``MonitorState`` da keshlaydi),
4. ``StoryEvent`` ga yozadi va — yuklab — forum topic'ga joylaydi,
5. ``MonitorState`` ni yangilaydi.

FILE_REFERENCE fix (osint'dan): story ``file_id``'ni boshqa chatga to'g'ridan-to'g'ri
yuborib bo'lmaydi (FILE_REFERENCE_EXPIRED). Avval DISKKA yuklab olamiz, keyin upload
qilamiz, keyin vaqtinchalik faylni O'CHIRAMIZ.

Reuse: project01/osint_bot/core/story_monitor.py + story_downloader.py. Global-sqlite
holat tenant-scoped repolar (sessions.*) bilan, kurigram esa lazy/``Any`` qilib qayta
yozilgan.

Dizayn qoidalari:
- Import paytida HECH QANDAY tarmoq/DB/Telegram chaqiruvi YO'Q.
- kurigram OG'IR/UNTYPED — ``Any`` orqali ishlatamiz; raw ``functions`` lazy import.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import logging
import os
import random
import tempfile
from typing import Any

from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.sessions import (
    MonitorStateRepo,
    MonitorStatus,
    MonitorTarget,
    MonitorTargetRepo,
    StoryEventRepo,
)
from tgplatform.shared.tenancy.context import TenantContext

__all__ = ["StoryMonitor", "filter_new_story_ids"]

logger = logging.getLogger(__name__)

#: Default poll interval (sekund) — workerda override qilinishi mumkin.
DEFAULT_POLL_INTERVAL_SEC = 300
#: Bir runda bitta target uchun maksimal story soni (flood/limit himoyasi).
DEFAULT_MAX_STORIES_PER_RUN = 10


def filter_new_story_ids(story_ids: list[int], last_story_id: int) -> list[int]:
    """``last_story_id`` dan katta ID'larni dedup qilib o'sish tartibida qaytaradi."""
    return sorted({sid for sid in story_ids if sid > last_story_id})


def _cleanup_temp_file(file_path: str | None) -> None:
    """Vaqtinchalik fayl bo'lsa o'chiradi (sinxron, best-effort)."""
    if file_path and os.path.exists(file_path):
        with contextlib.suppress(OSError):
            os.remove(file_path)


class StoryMonitor:
    """Bitta tenant uchun story sync xizmati (kurigram client bilan ishlaydi).

    Worker uni bir marta yaratadi va ``run_loop`` ni AVTOMATIK ishga tushiradi
    (osint'dagi "faqat buyruqda yonadi" bug'i takrorlanmaydi).
    """

    def __init__(
        self,
        ctx: TenantContext,
        topic_chat_id: int,
        *,
        poll_interval_sec: int = DEFAULT_POLL_INTERVAL_SEC,
        upload_enabled: bool = True,
        max_stories_per_run: int = DEFAULT_MAX_STORIES_PER_RUN,
        save_dir: str | None = None,
    ) -> None:
        self.ctx = ctx
        self.topic_chat_id = topic_chat_id
        self.poll_interval_sec = poll_interval_sec
        self.upload_enabled = upload_enabled
        self.max_stories_per_run = max_stories_per_run
        self.save_dir = save_dir or os.path.join(tempfile.gettempdir(), "tgplatform_stories")
        self._running = False

    # ───────────────────────── repolar (tenant-scoped) ─────────────────────────
    async def _list_active_targets(self) -> list[MonitorTarget]:
        async with session_scope() as session:
            repo = MonitorTargetRepo(session, tenant_id=self.ctx.tenant_id)
            targets = await repo.list_active()
            # Faqat rozilik attestatsiyasi BOR targetlarni qaytaramiz.
            return [t for t in targets if t.consent_attested and t.status == MonitorStatus.ACTIVE]

    async def _get_state(self, target_key: str) -> tuple[int | None, int]:
        async with session_scope() as session:
            repo = MonitorStateRepo(session, tenant_id=self.ctx.tenant_id)
            state = await repo.get_by_key(target_key)
            if state is None:
                return None, 0
            return state.message_thread_id, state.last_story_id

    async def _upsert_state(
        self, target_key: str, message_thread_id: int | None, last_story_id: int
    ) -> None:
        async with session_scope() as session:
            repo = MonitorStateRepo(session, tenant_id=self.ctx.tenant_id)
            state = await repo.get_by_key(target_key)
            if state is None:
                await repo.add(
                    target_key=target_key,
                    message_thread_id=message_thread_id,
                    last_story_id=last_story_id,
                )
            else:
                if message_thread_id is not None:
                    state.message_thread_id = message_thread_id
                state.last_story_id = last_story_id
                await session.flush()

    async def _record_event(self, target_key: str, story_id: int, *, uploaded: bool) -> None:
        async with session_scope() as session:
            repo = StoryEventRepo(session, tenant_id=self.ctx.tenant_id)
            existing = await repo.get_event(target_key, story_id)
            if existing is None:
                await repo.add(target_key=target_key, story_id=story_id, uploaded=uploaded)
            elif uploaded and not existing.uploaded:
                existing.uploaded = True
                await session.flush()

    # ───────────────────────── Telegram (kurigram, lazy/Any) ─────────────────────────
    async def _detect_new_story_ids(
        self, client: Any, lookup: str | int, last_story_id: int
    ) -> tuple[Any, list[int]]:
        """Faol story'lardan ``last_story_id`` dan keyingi yangilarini topadi."""
        # pyrogram.raw untyped/lazy — `Any` orqali ishlatamiz (attr-defined yo'q).
        functions: Any = importlib.import_module("pyrogram.raw.functions")

        peer = await client.resolve_peer(lookup)
        user = await client.get_users(lookup)
        active = await client.invoke(functions.stories.GetPeerStories(peer=peer))

        story_ids: list[int] = []
        stories_wrap = getattr(active, "stories", None)
        inner = getattr(stories_wrap, "stories", None)
        if inner:
            story_ids = [int(s.id) for s in inner]

        new_ids = filter_new_story_ids(story_ids, last_story_id)[: self.max_stories_per_run]
        return user, new_ids

    async def _ensure_forum_topic(
        self,
        client: Any,
        *,
        message_thread_id: int | None,
        topic_title: str,
    ) -> int:
        """Mavjud thread'ni qaytaradi yoki yangi forum topic yaratadi."""
        if message_thread_id:
            return message_thread_id

        # pyrogram.raw untyped/lazy — `Any` orqali ishlatamiz (attr-defined yo'q).
        functions: Any = importlib.import_module("pyrogram.raw.functions")

        created = await client.invoke(
            functions.messages.CreateForumTopic(
                peer=await client.resolve_peer(self.topic_chat_id),
                title=topic_title,
                random_id=random.randint(1, 2**63 - 1),  # noqa: S311 - Telegram random_id, no crypto needed
            )
        )
        thread_id = (
            getattr(created, "topic_id", None)
            or getattr(created, "message_thread_id", None)
            or getattr(created, "id", None)
        )
        for update in getattr(created, "updates", None) or []:
            msg = getattr(update, "message", None)
            msg_id = getattr(msg, "id", None)
            if msg_id is not None:
                thread_id = msg_id
                break
        if not thread_id:
            raise RuntimeError("Forum topic javobidan thread_id aniqlanmadi.")
        return int(thread_id)

    async def _upload_story(
        self,
        client: Any,
        story: Any,
        *,
        message_thread_id: int,
        user_id: int,
    ) -> bool:
        """Bitta story'ni diskka yuklab, topic'ga joylab, faylni o'chiradi.

        FILE_REFERENCE_EXPIRED'dan qochish uchun avval download, keyin upload.
        """
        caption = f"Story id: {story.id}"
        base_name = os.path.join(self.save_dir, f"story_{user_id}_{story.id}")
        file_path: str | None = None
        try:
            video = getattr(story, "video", None)
            photo = getattr(story, "photo", None)
            animation = getattr(story, "animation", None)
            if video:
                file_path = await client.download_media(video.file_id, file_name=base_name + ".mp4")
                await client.send_video(
                    chat_id=self.topic_chat_id,
                    video=file_path,
                    message_thread_id=message_thread_id,
                    caption=caption,
                )
            elif animation:
                file_path = await client.download_media(
                    animation.file_id, file_name=base_name + ".mp4"
                )
                await client.send_video(
                    chat_id=self.topic_chat_id,
                    video=file_path,
                    message_thread_id=message_thread_id,
                    caption=caption,
                )
            elif photo:
                file_path = await client.download_media(photo.file_id, file_name=base_name + ".jpg")
                await client.send_photo(
                    chat_id=self.topic_chat_id,
                    photo=file_path,
                    message_thread_id=message_thread_id,
                    caption=caption,
                )
            else:
                return False
            return True
        except Exception:
            logger.exception("Story yuborilmadi: user=%s story_id=%s", user_id, story.id)
            return False
        finally:
            _cleanup_temp_file(file_path)

    # ───────────────────────── sync ─────────────────────────
    async def sync_target(self, client: Any, target: MonitorTarget) -> int:
        """Bitta target uchun yangi story'larni sync qiladi. Qaytaradi: yuborilgan soni.

        Peer resolg'i uchun ID afzal (split-brain bug oldini oladi).
        """
        lookup: str | int | None = target.target_id or target.target_username
        if not lookup:
            logger.warning("Target lookup qiymati yo'q: %s", target.target_key)
            return 0

        os.makedirs(self.save_dir, exist_ok=True)
        message_thread_id, last_story_id = await self._get_state(target.target_key)

        user, new_ids = await self._detect_new_story_ids(client, lookup, last_story_id)
        if not new_ids:
            return 0

        topic_title = (
            f"@{target.target_username}" if target.target_username else f"user_{target.target_id}"
        )
        message_thread_id = await self._ensure_forum_topic(
            client, message_thread_id=message_thread_id, topic_title=topic_title
        )

        for sid in new_ids:
            await self._record_event(target.target_key, sid, uploaded=False)

        sent_count = 0
        if self.upload_enabled:
            stories = await client.get_stories(user.id, new_ids)
            for story in stories:
                ok = await self._upload_story(
                    client,
                    story,
                    message_thread_id=message_thread_id,
                    user_id=int(user.id),
                )
                if ok:
                    sent_count += 1
                    await self._record_event(target.target_key, int(story.id), uploaded=True)

        await self._upsert_state(target.target_key, message_thread_id, max(new_ids))
        return sent_count

    async def run_once(self, client: Any) -> int:
        """Barcha faol/rozilikli targetlarni bir marta sync qiladi. Qaytaradi: jami yuborilgan."""
        targets = await self._list_active_targets()
        total = 0
        for target in targets:
            try:
                total += await self.sync_target(client, target)
            except Exception:
                logger.exception("Target sync xatosi: %s", target.target_key)
        if targets:
            logger.info(
                "Story sync: %d target, %d yangi story yuborildi (upload=%s)",
                len(targets),
                total,
                self.upload_enabled,
            )
        return total

    async def run_loop(self, client: Any) -> None:
        """Davriy sync loop — worker tomonidan AVTOMATIK fon-taskda ishga tushiriladi."""
        self._running = True
        logger.info(
            "Story monitor loop ishga tushdi (tenant=%s, interval=%ss)",
            self.ctx.tenant_id,
            self.poll_interval_sec,
        )
        while self._running:
            try:
                await self.run_once(client)
            except Exception:
                logger.exception("Story monitor loop xatosi")
            await asyncio.sleep(self.poll_interval_sec)

    def stop(self) -> None:
        self._running = False
