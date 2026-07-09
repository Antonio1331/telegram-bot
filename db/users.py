"""CRUD для пользователей."""
from db.database import get_pool


async def upsert_user(user_id: int, name: str | None = None, timezone: str | None = None):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO users (user_id, name, timezone)
            VALUES ($1, $2, COALESCE($3, 'Europe/Moscow'))
            ON CONFLICT (user_id) DO UPDATE
                SET name = COALESCE(EXCLUDED.name, users.name),
                    last_active = now()
            """,
            user_id, name, timezone,
        )


async def get_user(user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)


async def touch_user(user_id: int):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET last_active = now() WHERE user_id = $1", user_id
        )


async def set_timezone(user_id: int, timezone: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET timezone = $2 WHERE user_id = $1", user_id, timezone
        )


async def get_all_users():
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch("SELECT * FROM users ORDER BY created_at DESC")


async def count_users() -> int:
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM users") or 0


async def count_new_users(interval: str) -> int:
    """Число пользователей, зарегистрированных за интервал (напр. '1 day', '7 days')."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT COUNT(*) FROM users WHERE created_at >= now() - $1::interval",
            interval,
        ) or 0


async def set_blocked(user_id: int, blocked: bool) -> bool:
    """Блокирует/разблокирует пользователя. True, если запись обновлена."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE users SET blocked = $2 WHERE user_id = $1", user_id, blocked
        )
        return result.endswith("1")


async def is_blocked(user_id: int) -> bool:
    pool = get_pool()
    async with pool.acquire() as conn:
        return bool(
            await conn.fetchval("SELECT blocked FROM users WHERE user_id = $1", user_id)
        )
