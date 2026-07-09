"""Общие константы: матрица Эйзенхауэра и подписи приоритетов."""

# Ключи приоритетов -> человекочитаемые подписи (матрица Эйзенхауэра)
PRIORITY_LABELS = {
    "important_urgent": "🔴 Важно и срочно",
    "important_not_urgent": "🟢 Важно, но не срочно",
    "urgent_not_important": "🟡 Срочно, но не важно",
    "not_important_not_urgent": "⚪️ Не важно и не срочно",
}

# Порядок вывода приоритетов
PRIORITY_ORDER = [
    "important_urgent",
    "important_not_urgent",
    "urgent_not_important",
    "not_important_not_urgent",
]

DEFAULT_PRIORITY = "important_not_urgent"
