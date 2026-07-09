"""CRUD для задач и недельная статистика."""
from db.database import get_pool
from constants import DEFAULT_PRIORITY


async def add_task(user_id: int, text: str, priority: str = DEFAULT_PRIORITY) -> int:
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO tasks (user_id, text, priority)
            VALUES ($1, $2, $3)
            RETURNING id
            """,
            user_id, text, priority,
        )
        return row["id"]


async def set_priority(task_id: int, user_id: int, priority: str) -> bool:
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE tasks SET priority = $3 WHERE id = $1 AND user_id = $2",
            task_id, user_id, priority,
        )
        return result.endswith("1")


async def list_active_tasks(user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT id, text, priority, created_at
            FROM tasks
            WHERE user_id = $1 AND status = 'active'
            ORDER BY
                CASE priority
                    WHEN 'important_urgent' THEN 1
                    WHEN 'important_not_urgent' THEN 2
                    WHEN 'urgent_not_important' THEN 3
                    ELSE 4
                END,
                created_at
            """,
            user_id,
        )


async def get_task(task_id: int, user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT * FROM tasks WHERE id = $1 AND user_id = $2", task_id, user_id
        )


async def complete_task(task_id: int, user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            UPDATE tasks
            SET status = 'done', completed_at = now()
            WHERE id = $1 AND user_id = $2 AND status = 'active'
            RETURNING id, text, priority
            """,
            task_id, user_id,
        )


async def weekly_stats(user_id: int):
    """Возвращает распределение выполненных за 7 дней задач по приоритетам и их общее число."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT priority, COUNT(*) AS cnt
            FROM tasks
            WHERE user_id = $1
              AND status = 'done'
              AND completed_at >= now() - INTERVAL '7 days'
            GROUP BY priority
            """,
            user_id,
        )
        total = await conn.fetchval(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE user_id = $1
              AND status = 'done'
              AND completed_at >= now() - INTERVAL '7 days'
            """,
            user_id,
        )
    return {r["priority"]: r["cnt"] for r in rows}, (total or 0)


async def last_task_time(user_id: int):
    """Время создания последней задачи (для контроля активности)."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT MAX(created_at) FROM tasks WHERE user_id = $1", user_id
        )


async def count_completed_tasks(interval: str | None = None) -> int:
    """Число выполненных задач по всем пользователям (опц. за интервал, напр. '7 days')."""
    pool = get_pool()
    async with pool.acquire() as conn:
        if interval is None:
            return await conn.fetchval(
                "SELECT COUNT(*) FROM tasks WHERE status = 'done'"
            ) or 0
        return await conn.fetchval(
            """
            SELECT COUNT(*) FROM tasks
            WHERE status = 'done' AND completed_at >= now() - $1::interval
            """,
            interval,
        ) or 0
