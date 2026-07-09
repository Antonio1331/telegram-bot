"""Инлайн-клавиатуры."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from constants import PRIORITY_LABELS, PRIORITY_ORDER


def priority_keyboard(task_id: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора приоритета по матрице Эйзенхауэра."""
    rows = [
        [InlineKeyboardButton(
            text=PRIORITY_LABELS[key], callback_data=f"prio:{task_id}:{key}"
        )]
        for key in PRIORITY_ORDER
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)
