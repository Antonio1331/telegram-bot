"""Планировщик утренних, вечерних и недельных рассылок.

Работает по схеме "ежечасного тика": каждый час проверяет локальное время
каждого пользователя и отправляет нужный ритуал. Это корректно учитывает
индивидуальные часовые пояса (п.4.4 ТЗ).
"""
import logging
from datetime import datetime, timezone as dt_timezone

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import EVENING_HOUR, INACTIVITY_DAYS, MORNING_HOUR, WEEKLY_HOUR
from constants import PRIORITY_LABELS, PRIORITY_ORDER
from db.reflections import weekly_avg_mood
from db.tasks import last_task_time, weekly_stats
from db.users import get_all_users
from services.gemini import generate_text
from state import awaiting_reflection

logger = logging.getLogger(__name__)

MORNING_TEXT = (
    "Доброе утро! ☀️ Давай мягко спланируем день.\n\n"
    "• Какие 3 самые важные задачи на сегодня?\n"
    "• Что из дел можно делегировать или отложить?\n\n"
    "Напиши мне — я помогу разложить всё по приоритетам."
)

EVENING_TEXT = (
    "Добрый вечер 🌙 Давай подведём итоги дня без осуждения.\n\n"
    "• Что удалось сделать?\n"
    "• Что было сложным?\n"
    "• Как ты себя чувствуешь?\n\n"
    "Напиши пару строк — я запишу и поддержу тебя."
)


async def _send(bot, user_id, text):
    try:
        await bot.send_message(user_id, text)
    except Exception as err:  # noqa: BLE001
        logger.warning("Не удалось отправить сообщение %s: %s", user_id, err)


async def _weekly_report(bot, user_id):
    stats, total = await weekly_stats(user_id)
    avg_mood = await weekly_avg_mood(user_id)
    lines = ["📊 Итоги недели\n", f"Выполнено задач: {total}"]
    for key in PRIORITY_ORDER:
        if stats.get(key):
            lines.append(f"  {PRIORITY_LABELS[key]}: {stats[key]}")
    if avg_mood is not None:
        lines.append(f"\nСредняя оценка настроения: {avg_mood}/5")
    summary = "\n".join(lines)

    try:
        verdict = await generate_text(
            "На основе этих итогов недели напиши 1-2 поддерживающих, "
            "мотивирующих предложения в женском роде:\n" + summary,
            max_output_tokens=200,
            user_id=user_id,
        )
        if verdict:
            summary += "\n\n" + verdict
    except Exception:  # noqa: BLE001
        pass
    await _send(bot, user_id, summary)


async def hourly_tick(bot):
    """Запускается каждый час: рассылает ритуалы по локальному времени пользователей."""
    users = await get_all_users()
    now_utc = datetime.now(dt_timezone.utc)
    for u in users:
        user_id = u["user_id"]
        tz_name = u["timezone"] or "Europe/Moscow"
        try:
            local = now_utc.astimezone(pytz.timezone(tz_name))
        except Exception:  # noqa: BLE001
            local = now_utc

        if local.hour == MORNING_HOUR:
            awaiting_reflection[user_id] = "morning"
            await _send(bot, user_id, MORNING_TEXT)
            # Проверка низкой активности (п.4.6 ТЗ)
            last = await last_task_time(user_id)
            if last is not None and (now_utc - last).days >= INACTIVITY_DAYS:
                await _send(
                    bot, user_id,
                    "Я рядом, когда будешь готова. Начни с малого 💛",
                )

        if local.hour == EVENING_HOUR:
            awaiting_reflection[user_id] = "evening"
            await _send(bot, user_id, EVENING_TEXT)

        # Недельная аналитика по воскресеньям (weekday() == 6)
        if local.weekday() == 6 and local.hour == WEEKLY_HOUR:
            await _weekly_report(bot, user_id)


def setup_scheduler(bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(hourly_tick, "cron", minute=0, args=[bot])
    scheduler.start()
    logger.info("Планировщик запущен")
    return scheduler
