"""Обработчики команд бота."""
import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from constants import PRIORITY_LABELS
from db.tasks import add_task, complete_task, list_active_tasks, set_priority
from db.users import upsert_user
from keyboards import priority_keyboard
from services.gemini import generate_motivation

logger = logging.getLogger(__name__)
router = Router()

HELP_TEXT = (
    "Вот что я умею:\n\n"
    "/start — знакомство и начало работы\n"
    "/add <текст> — добавить задачу (я помогу определить приоритет)\n"
    "/tasks — показать активные задачи\n"
    "/done <ID> — отметить задачу выполненной\n"
    "/motivate — получить поддержку и мотивацию\n"
    "/help — эта справка\n\n"
    "А ещё ты можешь просто писать мне о своих делах и чувствах — "
    "я рядом и помогу разложить всё по полочкам. 🌿"
)


@router.message(CommandStart())
async def cmd_start(message: Message):
    name = message.from_user.first_name
    await upsert_user(message.from_user.id, name=name)
    await message.answer(
        f"Привет, {name}! 🌸\n\n"
        "Я твой личный коуч-помощник. Вместе мы перейдём от хаоса и усталости "
        "к спокойной системе, где важное — делается, а срочное и неважное — "
        "ограничивается или делегируется.\n\n"
        "Расскажи, как ты сейчас? Много ли всего навалилось, какая у тебя энергия?\n\n"
        "Напиши /help, чтобы увидеть список команд."
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(HELP_TEXT)


@router.message(Command("add"))
async def cmd_add(message: Message, command: CommandObject):
    text = (command.args or "").strip()
    if not text:
        await message.answer(
            "Напиши задачу после команды, например:\n/add Подготовить отчёт"
        )
        return
    await upsert_user(message.from_user.id, name=message.from_user.first_name)
    task_id = await add_task(message.from_user.id, text)
    await message.answer(
        f"Записала задачу (ID {task_id}):\n«{text}»\n\n"
        "Давай определим её место в матрице. Что это для тебя?",
        reply_markup=priority_keyboard(task_id),
    )


@router.callback_query(lambda c: c.data and c.data.startswith("prio:"))
async def on_priority(callback: CallbackQuery):
    _, task_id_str, priority = callback.data.split(":", 2)
    ok = await set_priority(int(task_id_str), callback.from_user.id, priority)
    if ok and callback.message:
        await callback.message.edit_text(
            f"{callback.message.text}\n\n"
            f"Приоритет: {PRIORITY_LABELS.get(priority, priority)} ✅"
        )
    await callback.answer("Готово")


@router.message(Command("tasks"))
async def cmd_tasks(message: Message):
    tasks = await list_active_tasks(message.from_user.id)
    if not tasks:
        await message.answer(
            "Пока активных задач нет. Можно выдохнуть 🌿 или добавить новую: /add"
        )
        return
    lines = ["Твои активные задачи:\n"]
    for t in tasks:
        lines.append(
            f"ID {t['id']} · {PRIORITY_LABELS.get(t['priority'], t['priority'])}\n"
            f"   {t['text']}"
        )
    lines.append("\nЗавершить задачу: /done <ID>")
    await message.answer("\n".join(lines))


@router.message(Command("done"))
async def cmd_done(message: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await message.answer("Укажи ID задачи, например: /done 3")
        return
    row = await complete_task(int(arg), message.from_user.id)
    if not row:
        await message.answer("Не нашла такую активную задачу. Проверь ID через /tasks.")
        return
    await message.answer(
        f"Отлично! Задача «{row['text']}» выполнена 🎉\n"
        "Ты молодец — каждый маленький шаг важен. Не забудь похвалить себя."
    )


@router.message(Command("motivate"))
async def cmd_motivate(message: Message):
    try:
        text = await generate_motivation(user_id=message.from_user.id)
    except Exception:  # noqa: BLE001
        text = "Ты справляешься лучше, чем тебе кажется. Начни с одного маленького шага 💛"
    await message.answer(text)
