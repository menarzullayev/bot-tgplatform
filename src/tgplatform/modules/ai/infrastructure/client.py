"""Async Anthropic wrapper — tenant-safe, lazy, global state'siz.

Eski `aibot/main.py` dagi `llm()` / `generate()` / `build_system()` mantig'i shu
yerga ko'chirildi, lekin yangi kontraktga moslab qayta yozildi:

* hech qanday modul-darajadagi global mijoz/holat yo'q — `AIClient` instansiyasi
  o'z mijozini ichida (lazy) saqlaydi;
* `anthropic.AsyncAnthropic` faqat birinchi `generate()` chaqirig'ida yaratiladi;
  IMPORT paytida HECH QANDAY tarmoq chaqirig'i bo'lmaydi;
* sinxron `messages.create` o'rniga to'liq `async` `await client.messages.create`.

`anthropic` — TYPED kutubxona, shu sabab modul-darajada import qilinadi.
"""

from __future__ import annotations

from typing import cast

import anthropic
from anthropic.types import (
    Base64ImageSourceParam,
    ContentBlockParam,
    ImageBlockParam,
    MessageParam,
    TextBlockParam,
)

DEFAULT_MAX_TOKENS = 1024
"""Javob uchun standart token chegarasi (eski botda MAX_TOKENS ~ shu atrofda)."""


class AIClient:
    """Tenant-darajasida ishlatish uchun async Anthropic wrapper.

    Mijoz lazy yaratiladi: `settings.anthropic_api_key` bo'sh bo'lsa `generate()`
    aniq `RuntimeError` ko'taradi (import paytida emas, ishlatish paytida).
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        model_light: str,
        *,
        max_tokens: int = DEFAULT_MAX_TOKENS,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._model_light = model_light
        self._max_tokens = max_tokens
        self._client: anthropic.AsyncAnthropic | None = None

    def _ensure_client(self) -> anthropic.AsyncAnthropic:
        """Mijozni lazy yaratadi; kalit bo'sh bo'lsa RuntimeError."""
        if not self._api_key:
            raise RuntimeError(
                "anthropic_api_key sozlanmagan — AIClient.generate() ishlamaydi. "
                "Settings.anthropic_api_key ni to'ldiring."
            )
        if self._client is None:
            self._client = anthropic.AsyncAnthropic(api_key=self._api_key)
        return self._client

    @staticmethod
    def build_system(
        persona: str,
        context_examples: list[str],
        facts: str | None = None,
    ) -> str:
        """Tizim (system) promptini yig'adi.

        Eski `build_system()` mantig'i: persona + uslub namunalari (RAG) + faktlar.
        Bo'sh qismlar tashlab yuboriladi; bloklar ikki qator bilan ajratiladi.
        """
        parts: list[str] = [persona.strip()]

        cleaned = [ex.strip() for ex in context_examples if ex.strip()]
        if cleaned:
            examples = "\n".join(f"- {ex}" for ex in cleaned)
            parts.append(
                "O'tmishda sen shunday yozgansan (uslub namunasi — so'zma-so'z "
                f"nusxa ko'chirma):\n{examples}"
            )

        if facts and facts.strip():
            parts.append(
                "FAKTLAR (aniq ma'lumot — faqat shulardan foydalan, to'qima):\n" + facts.strip()
            )

        return "\n\n".join(p for p in parts if p)

    async def generate(
        self,
        system: str,
        messages: list[dict[str, object]],
        *,
        light: bool = False,
        image_b64: str | None = None,
    ) -> str:
        """Anthropic'dan javob oladi va matn (str) qaytaradi.

        Model-tier: `light=True` → `model_light`, aks holda `model`.
        `image_b64` berilsa, oxirgi `user` xabariga rasm bloki sifatida ulanadi
        (PNG/JPEG farqsiz — `image/*` media-type avtomatik aniqlanmaydi, PNG deb
        olinadi; chaqiruvchi kerak bo'lsa boshqacha kodlashi mumkin).
        """
        client = self._ensure_client()
        model = self._model_light if light else self._model

        api_messages: list[MessageParam] = [self._to_message_param(m) for m in messages]
        if image_b64 is not None:
            api_messages = self._attach_image(api_messages, image_b64)

        response = await client.messages.create(
            model=model,
            max_tokens=self._max_tokens,
            system=system,
            messages=api_messages,
        )

        chunks = [block.text for block in response.content if block.type == "text"]
        return "".join(chunks).strip()

    @staticmethod
    def _to_message_param(message: dict[str, object]) -> MessageParam:
        """`{"role": ..., "content": ...}` dict'ni typed MessageParam'ga aylantiradi.

        Kontrakt `list[dict]` (untyped) qabul qiladi, lekin Anthropic SDK typed
        `MessageParam` kutadi — shu sababli `role`/`content` ni aniq tekshiramiz.
        Faqat str yoki content-bloklar ro'yxati ko'rinishidagi `content` qo'llanadi.
        """
        role = message.get("role")
        if role not in ("user", "assistant"):
            raise ValueError(f"Noto'g'ri role: {role!r} (user/assistant kutilgan)")
        content = message.get("content")
        if isinstance(content, str):
            return cast(MessageParam, {"role": role, "content": content})
        if isinstance(content, list):
            blocks: list[ContentBlockParam] = [
                cast("ContentBlockParam", b) for b in content if isinstance(b, dict)
            ]
            return cast(MessageParam, {"role": role, "content": blocks})
        raise ValueError(
            f"Noto'g'ri content turi: {type(content).__name__} (str yoki list kutilgan)"
        )

    @staticmethod
    def _attach_image(
        messages: list[MessageParam],
        image_b64: str,
    ) -> list[MessageParam]:
        """Rasm blokini oxirgi `user` xabariga (yoki yangi xabarga) ulaydi."""
        image_block = ImageBlockParam(
            type="image",
            source=Base64ImageSourceParam(
                type="base64",
                media_type="image/png",
                data=image_b64,
            ),
        )

        result = list(messages)
        if result and result[-1]["role"] == "user":
            content = result[-1]["content"]
            blocks: list[ContentBlockParam] = []
            if isinstance(content, str):
                blocks.append(TextBlockParam(type="text", text=content))
            else:
                blocks.extend(cast("list[ContentBlockParam]", list(content)))
            blocks.insert(0, image_block)
            result[-1] = cast(MessageParam, {"role": "user", "content": blocks})
        else:
            result.append(cast(MessageParam, {"role": "user", "content": [image_block]}))
        return result


__all__ = [
    "DEFAULT_MAX_TOKENS",
    "AIClient",
    "MessageParam",
    "TextBlockParam",
]
