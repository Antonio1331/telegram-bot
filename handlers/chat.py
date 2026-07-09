"""Обработчик свободного диалога (коуч на базе Gemini)."""
import logging

from aiogram import F, Router
from aiogram.types import Message

from config import MAX_HISTORY_MESSAGES
from constants import PRIORITY_LABELS
from db.messages import add_message, recent_messages
from db.reflections import add_reflection
from db.tasks import list_active_tasks
from db.users import upsert_user
from services.gemini import generate_coach_reply, generate_motivation
from state import awaiting_reflection

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message):
    user_id = message.from_user.id
    text = message.text.strip()
    await upsert_user(user_id, name=message.from_user.first_name)

    # Фраза-триггер мотивации (п.4.6 ТЗ)
    if text.lower() in {"подбодри", "подбодри меня"}:
        try:
            await message.answer(await generate_motivation(user_id=user_id))
        except Exception:  # noqa: BLE001
            await message.answer(
                "Ты справляешься. Сделай один маленький шаг — этого достаточно 💛"
            )
        return

    # Если ждём рефлексию (после утреннего/вечернего ритуала) — сохраняем её
    kind = awaiting_reflection.pop(user_id, None)
    if kind:
        await add_reflection(user_id, kind, text)

    try:
        await message.bot.send_chat_action(message.chat.id, "typing")
    except Exception:  # noqa: BLE001
        pass

    tasks = await list_active_tasks(user_id)
    tasks_context = "\n".join(
        f"- [{PRIORITY_LABELS.get(t['priority'], t['priority'])}] {t['text']}"
        for t in tasks
    ) or None

    history = await recent_messages(user_id, MAX_HISTORY_MESSAGES)

    try:
        reply = await generate_coach_reply(
            text, history=history, tasks_context=tasks_context, user_id=user_id
        )
    except Exception:  # noqa: BLE001
        logger.exception("Ошибка при обращении к Gemini")
        await message.answer(
            "Прости, я сейчас не смогла ответить — что-то со связью. "
            "Попробуй, пожалуйста, чуть позже 🙏"
        )
        return

    await add_message(user_id, "user", text)
    await add_message(user_id, "model", reply)
    await message.answer(reply)
