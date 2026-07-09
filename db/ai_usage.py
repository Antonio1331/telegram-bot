"""Учёт использования ИИ (Gemini): количество запросов и токенов."""
from db.database import get_pool


async def log_usage(user_id: int | None, model: str,
                    input_tokens: int = 0, output_tokens: int = 0):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO ai_usage (user_id, model, input_tokens, output_tokens)
            VALUES ($1, $2, $3, $4)
            """,
            user_id, model, input_tokens, output_tokens,
        )


async def usage_totals():
    """Общая статистика использования ИИ за всё время."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            SELECT COUNT(*)                        AS requests,
                   COALESCE(SUM(input_tokens), 0)  AS input_tokens,
                   COALESCE(SUM(output_tokens), 0) AS output_tokens
            FROM ai_usage
            """
        )


async def usage_for_interval(interval: str):
    """Статистика ИИ за интервал (напр. '1 day', '7 days', '30 days')."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            SELECT COUNT(*)                                       AS requests,
                   COALESCE(SUM(input_tokens + output_tokens), 0) AS tokens
            FROM ai_usage
            WHERE created_at >= now() - $1::interval
            """,
            interval,
        )
