"""Хранение утренних/вечерних рефлексий."""
from db.database import get_pool


async def add_reflection(user_id: int, kind: str, content: str, mood: int | None = None):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO reflections (user_id, kind, content, mood)
            VALUES ($1, $2, $3, $4)
            """,
            user_id, kind, content, mood,
        )


async def weekly_avg_mood(user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(
            """
            SELECT AVG(mood)::numeric(10,1)
            FROM reflections
            WHERE user_id = $1
              AND mood IS NOT NULL
              AND created_at >= now() - INTERVAL '7 days'
            """,
            user_id,
        )
