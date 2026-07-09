"""Админ-панель: просмотр пользователей, статистика и блокировка (п. по запросу).

Доступ только для user_id из ADMIN_USER_IDS. Команды:
  /admin              — панель с кнопками
  /users              — список всех пользователей
  /stats              — статистика (новые пользователи, задачи, ИИ)
  /block <user_id>    — заблокировать пользователя
  /unblock <user_id>  — разблокировать пользователя
"""
import logging

from aiogram import F, Router
from aiogram.filters import BaseFilter, Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import ADMIN_USER_IDS
from db.ai_usage import usage_for_interval, usage_totals
from db.tasks import count_completed_tasks
from db.users import (
    count_new_users,
    count_users,
    get_all_users,
    get_user,
    set_blocked,
)

logger = logging.getLogger(__name__)


class AdminFilter(BaseFilter):
    """Пропускает только администраторов из ADMIN_USER_IDS."""

    async def __call__(self, event) -> bool:
        user = getattr(event, "from_user", None)
        return bool(user and user.id in ADMIN_USER_IDS)


router = Router()
# Весь роутер доступен только администраторам; остальные апдейты идут дальше.
router.message.filter(AdminFilter())
router.callback_query.filter(AdminFilter())


def _panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001F465 Пользователи", callback_data="admin:users")],
        [InlineKeyboardButton(text="\U0001F4CA Статистика", callback_data="admin:stats")],
    ])


ADMIN_HELP = (
    "\U0001F6E0 Админ-панель\n\n"
    "Команды:\n"
    "/users — список всех пользователей\n"
    "/stats — статистика (пользователи, задачи, ИИ)\n"
    "/block <user_id> — заблокировать пользователя\n"
    "/unblock <user_id> — разблокировать пользователя"
)


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    await message.answer(ADMIN_HELP, reply_markup=_panel_keyboard())


async def _format_users() -> str:
    users = await get_all_users()
    if not users:
        return "Пользователей пока нет."
    lines = [f"\U0001F465 Всего пользователей: {len(users)}\n"]
    for u in users[:50]:
        status = "\U0001F6AB" if u["blocked"] else "\u2705"
        name = u["name"] or "—"
        created = u["created_at"].strftime("%Y-%m-%d")
        lines.append(f"{status} {u['user_id']} · {name} · с {created}")
    if len(users) > 50:
        lines.append(f"\n…и ещё {len(users) - 50}. Показаны первые 50 (новые сверху).")
    return "\n".join(lines)


@router.message(Command("users"))
async def cmd_users(message: Message):
    await message.answer(await _format_users())


@router.callback_query(F.data == "admin:users")
async def cb_users(callback: CallbackQuery):
    if callback.message:
        await callback.message.answer(await _format_users())
    await callback.answer()


async def _format_stats() -> str:
    total_users = await count_users()
    new_day = await count_new_users("1 day")
    new_week = await count_new_users("7 days")
    new_month = await count_new_users("30 days")

    done_total = await count_completed_tasks()
    done_week = await count_completed_tasks("7 days")
    done_month = await count_completed_tasks("30 days")

    ai_total = await usage_totals()
    ai_day = await usage_for_interval("1 day")
    ai_week = await usage_for_interval("7 days")
    ai_month = await usage_for_interval("30 days")
    ai_tokens_total = ai_total["input_tokens"] + ai_total["output_tokens"]

    return (
        "\U0001F4CA Статистика\n\n"
        "\U0001F465 Пользователи\n"
        f"  Всего: {total_users}\n"
        f"  Новых за день: {new_day}\n"
        f"  Новых за неделю: {new_week}\n"
        f"  Новых за месяц: {new_month}\n\n"
        "\u2705 Выполненные задачи\n"
        f"  За всё время: {done_total}\n"
        f"  За неделю: {done_week}\n"
        f"  За месяц: {done_month}\n\n"
        "\U0001F916 Использование ИИ (Gemini)\n"
        f"  Запросов всего: {ai_total['requests']} ({ai_tokens_total} токенов)\n"
        f"  За день: {ai_day['requests']} запр. / {ai_day['tokens']} токенов\n"
        f"  За неделю: {ai_week['requests']} запр. / {ai_week['tokens']} токенов\n"
        f"  За месяц: {ai_month['requests']} запр. / {ai_month['tokens']} токенов"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    await message.answer(await _format_stats())


@router.callback_query(F.data == "admin:stats")
async def cb_stats(callback: CallbackQuery):
    if callback.message:
        await callback.message.answer(await _format_stats())
    await callback.answer()


@router.message(Command("block"))
async def cmd_block(message: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        await message.answer("Укажи ID пользователя: /block 123456789")
        return
    user_id = int(arg)
    if user_id in ADMIN_USER_IDS:
        await message.answer("Нельзя заблокировать администратора.")
        return
    if await get_user(user_id) is None:
        await message.answer("Пользователь не найден в базе.")
        return
    await set_blocked(user_id, True)
    await message.answer(f"\U0001F6AB Пользователь {user_id} заблокирован.")


@router.message(Command("unblock"))
async def cmd_unblock(message: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        await message.answer("Укажи ID пользователя: /unblock 123456789")
        return
    user_id = int(arg)
    if await get_user(user_id) is None:
        await message.answer("Пользователь не найден в базе.")
        return
    await set_blocked(user_id, False)
    await message.answer(f"\u2705 Пользователь {user_id} разблокирован.")
