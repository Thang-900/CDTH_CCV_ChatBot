from __future__ import annotations

import os
from functools import lru_cache
from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq


class LLMUnavailableError(RuntimeError):
    """Ném ra khi thiếu GROQ_API_KEY, timeout, hoặc Groq API gặp sự cố."""


class GroqSettings:
    def __init__(self) -> None:
        self.api_key: str | None = os.getenv("GROQ_API_KEY")
        self.evaluator_model: str = os.getenv(
            "GROQ_EVALUATOR_MODEL", "llama-3.1-8b-instant"
        )
        self.dialogue_model: str = os.getenv(
            "GROQ_DIALOGUE_MODEL", "llama-3.3-70b-versatile"
        )
        self.timeout_seconds: float = float(os.getenv("GROQ_TIMEOUT", "20.0"))


@lru_cache(maxsize=1)
def get_groq_settings() -> GroqSettings:
    return GroqSettings()


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    settings = get_groq_settings()
    if not settings.api_key:
        raise LLMUnavailableError("Chưa cấu hình biến môi trường GROQ_API_KEY.")
    return Groq(api_key=settings.api_key, timeout=settings.timeout_seconds)


def call_groq_chat(
    *,
    messages: list[dict[str, str]],
    model: str,
    temperature: float = 0.7,
    max_tokens: int = 512,
    json_mode: bool = False,
) -> str:
    """Wrapper chuẩn hóa lời gọi Groq Chat Completions và gom lỗi về LLMUnavailableError."""
    client = get_groq_client()
    kwargs: dict = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        completion = client.chat.completions.create(**kwargs)
    except (APITimeoutError, APIConnectionError, APIStatusError) as exc:
        raise LLMUnavailableError(f"Lỗi kết nối Groq API: {exc}") from exc
    except Exception as exc:
        raise LLMUnavailableError(f"Lỗi không xác định từ Groq: {exc}") from exc

    content = completion.choices[0].message.content if completion.choices else None
    if not content or not content.strip():
        raise LLMUnavailableError("Groq trả về nội dung rỗng.")
    return content.strip()