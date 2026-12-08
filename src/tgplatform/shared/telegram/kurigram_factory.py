"""kurigram (userbot) Client fabrikasi — tenant session_string asosida.

kurigram OG'IR/UNTYPED kutubxona: u FAQAT funksiya ichida LAZY import qilinadi.
Modul import paytida hech qanday tarmoq/Telegram chaqiruvi bo'lmaydi.
`make_userbot_client` faqat Client obyektini quradi — start()/stop() chaqirmaydi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    # Faqat tip-tekshiruvda; runtime'da import bo'lmaydi (kurigram untyped/optional).
    from kurigram import Client


def make_userbot_client(
    session_string: str,
    api_id: int,
    api_hash: str,
    name: str,
) -> Client:
    """Tenant userbot uchun kurigram `Client` quradi (in-memory session).

    Args:
        session_string: Avval generatsiya qilingan kurigram session string'i.
        api_id: Telegram API ID.
        api_hash: Telegram API hash.
        name: Client nomi (logging/identifikatsiya uchun; faylga yozilmaydi).

    Returns:
        Ulanmagan kurigram `Client` obyekti. start()/stop() chaqiruvchining
        zimmasida.

    Raises:
        RuntimeError: kurigram o'rnatilmagan bo'lsa (ImportError graceful).
    """
    try:
        from kurigram import Client as _Client
    except ImportError as exc:  # pragma: no cover - muhitga bog'liq
        raise RuntimeError(
            "kurigram o'rnatilmagan. Userbot funksiyasi uchun "
            "'pip install \"tgplatform[runtime]\"' (yoki 'Kurigram') o'rnating."
        ) from exc

    return cast(
        "Client",
        _Client(
            name=name,
            api_id=api_id,
            api_hash=api_hash,
            session_string=session_string,
            in_memory=True,
        ),
    )
