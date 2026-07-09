"""Сервис интеграции с Google Gemini API (асинхронный клиент)."""
import asyncio
import logging
import random

from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODEL,
    GEMINI_MAX_REPLY_CHARS,
    GEMINI_MODEL,
)
from db.ai_usage import log_usage
from prompts import MOTIVATION_PROMPT, SYSTEM_PROMPT

logger = logging.getLogger(__name__)

_client = genai.Client(api_key=GEMINI_API_KEY)

# Маркеры временных (retriable) сбоев API — их имеет смысл повторять.
_TRANSIENT_MARKERS = (
    "503", "unavailable", "500", "internal", "429", "resource_exhausted",
    "overloaded", "high demand", "deadline", "timeout", "temporarily",
)


def _is_transient(err: Exception) -> bool:
    """True, если ошибка временная и запрос имеет смысл повторить."""
    code = getattr(err, "code", None) or getattr(err, "status_code", None)
    if code in (429, 500, 503):
        return True
    text = str(err).lower()
    return any(marker in text for marker in _TRANSIENT_MARKERS)


def _truncate(text: str, max_chars: int | None) -> str:
    """Аккуратно обрезает текст до max_chars по границе предложения/слова."""
    if not max_chars or len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    best = -1
    for sep in (". ", "! ", "? ", "\n"):
        best = max(best, cut.rfind(sep))
    if best >= max_chars * 0.5:
        return cut[: best + 1].strip()
    space = cut.rfind(" ")
    if space >= max_chars * 0.5:
        cut = cut[:space]
    return cut.rstrip() + "\u2026"


async def _record_usage(user_id, response, model: str) -> None:
    """Сохраняет статистику токенов запроса для админ-панели."""
    try:
        meta = getattr(response, "usage_metadata", None)
        input_tokens = int(getattr(meta, "prompt_token_count", 0) or 0)
        output_tokens = int(getattr(meta, "candidates_token_count", 0) or 0)
        await log_usage(user_id, model, input_tokens, output_tokens)
    except Exception:  # noqa: BLE001
        logger.exception("Не удалось записать статистику использования ИИ")


def _models() -> list[str]:
    """Основная модель + запасная (если задана и отличается)."""
    models = [GEMINI_MODEL]
    if GEMINI_FALLBACK_MODEL and GEMINI_FALLBACK_MODEL != GEMINI_MODEL:
        models.append(GEMINI_FALLBACK_MODEL)
    return models


async def _generate(contents, system_instruction, max_output_tokens=256,
                    temperature=0.8, retries=4, user_id=None, max_chars=None):
    """Вызывает Gemini с повторными попытками и переключением на запасную модель.

    - Временные ошибки (503/500/429, перегрузка) — экспоненциальный backoff + jitter.
    - Постоянные (неверный ключ, нет доступа) — прокидываются сразу, без повторов.
    - Если основная модель недоступна — пробуем GEMINI_FALLBACK_MODEL.
    """
    last_err = None
    for model in _models():
        for attempt in range(retries):
            try:
                response = await _client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=max_output_tokens,
                        temperature=temperature,
                    ),
                )
                await _record_usage(user_id, response, model)
                return _truncate((response.text or "").strip(), max_chars)
            except Exception as err:  # noqa: BLE001
                last_err = err
                if not _is_transient(err):
                    logger.error("Gemini: постоянная ошибка на %s: %s", model, err)
                    raise
                delay = min(30.0, 1.5 * (2 ** attempt)) + random.uniform(0, 0.75)
                logger.warning(
                    "Gemini %s: временный сбой (попытка %s/%s, пауза %.1fс): %s",
                    model, attempt + 1, retries, delay, err,
                )
                await asyncio.sleep(delay)
        logger.warning("Gemini: модель %s недоступна, перехожу к следующей (если есть)", model)
    raise last_err


def _token_budget(max_chars: int) -> int:
    """Щедрый потолок токенов, чтобы модель успевала естественно завершить ответ.

    Кириллица «тяжелее» в токенах, поэтому берём запас (~2 токена на символ),
    чтобы ответ не обрывался на полуслове. Экономию даёт инструкция в промпте:
    модель сама останавливается, когда закончила мысль, а потолок — лишь страховка.
    """
    return max(512, int(max_chars * 2))


async def generate_coach_reply(user_message: str, history=None,
                               tasks_context: str | None = None,
                               user_id=None) -> str:
    """Ответ коуча с учётом истории диалога и списка активных задач."""
    system_instruction = SYSTEM_PROMPT
    if tasks_context:
        system_instruction += "\n\nАктивные задачи пользовательницы:\n" + tasks_context

    contents = []
    for role, content in (history or []):
        # роли Gemini: 'user' и 'model'
        contents.append(types.Content(role=role, parts=[types.Part(text=content)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    return await _generate(
        contents, system_instruction,
        max_output_tokens=_token_budget(GEMINI_MAX_REPLY_CHARS),
        user_id=user_id, max_chars=GEMINI_MAX_REPLY_CHARS,
    )


async def generate_motivation(user_id=None) -> str:
    return await _generate(
        MOTIVATION_PROMPT, SYSTEM_PROMPT,
        max_output_tokens=_token_budget(GEMINI_MAX_REPLY_CHARS),
        temperature=1.0, user_id=user_id, max_chars=GEMINI_MAX_REPLY_CHARS,
    )


async def generate_text(prompt: str, max_output_tokens: int = 512, user_id=None,
                        max_chars=None) -> str:
    return await _generate(
        prompt, SYSTEM_PROMPT, max_output_tokens=max_output_tokens,
        user_id=user_id, max_chars=max_chars,
    )
