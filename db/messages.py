"""Хранение истории диалога для контекста Gemini."""
from db.database import get_pool


async def add_message(user_id: int, role: str, content: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO messages (user_id, role, content) VALUES ($1, $2, $3)",
            user_id, role, content,
        )


async def recent_messages(user_id: int, limit: int = 5):
    """Возвращает последние сообщения в хронологическом порядке (старые -> новые)."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT role, content
            FROM (
                SELECT role, content, created_at
                FROM messages
                WHERE user_id = $1
                ORDER BY created_at DESC
                LIMIT $2
            ) sub
            ORDER BY created_at ASC
            """,
            user_id, limit,
        )
    return [(r["role"], r["content"]) for r in rows]
