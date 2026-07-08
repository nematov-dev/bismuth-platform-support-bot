"""All PostgreSQL access lives here (raw SQL via asyncpg, no ORM)."""
from __future__ import annotations

import os
from typing import Any, Optional

import asyncpg

from bot.config import DATABASE_URL

_pool: Optional[asyncpg.Pool] = None


async def init_db() -> asyncpg.Pool:
    """Create the connection pool and make sure the schema exists."""
    global _pool
    _pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=10)

    schema_path = os.path.join(os.path.dirname(__file__), "..", "sql", "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    async with _pool.acquire() as conn:
        await conn.execute(schema_sql)

    return _pool


async def close_db() -> None:
    if _pool is not None:
        await _pool.close()


def pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("DB pool is not initialized yet - call init_db() first.")
    return _pool


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

async def upsert_user(tg_id: int, username: str | None, full_name: str, language: str) -> asyncpg.Record:
    """Insert or update the user. The returned record has an extra `is_new`
    column (True the first time this tg_id is ever seen)."""
    query = """
        INSERT INTO users (tg_id, username, full_name, language)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (tg_id) DO UPDATE
            SET username = EXCLUDED.username,
                full_name = EXCLUDED.full_name,
                language = EXCLUDED.language
        RETURNING *, (xmax = 0) AS is_new;
    """
    async with pool().acquire() as conn:
        return await conn.fetchrow(query, tg_id, username, full_name, language)


async def get_user_by_tg_id(tg_id: int) -> Optional[asyncpg.Record]:
    async with pool().acquire() as conn:
        return await conn.fetchrow("SELECT * FROM users WHERE tg_id = $1;", tg_id)


async def set_user_role(tg_id: int, role: str) -> None:
    async with pool().acquire() as conn:
        await conn.execute("UPDATE users SET role = $1 WHERE tg_id = $2;", role, tg_id)


async def set_user_phone(tg_id: int, phone: str) -> None:
    async with pool().acquire() as conn:
        await conn.execute(
            "UPDATE users SET phone = $1, contact_sent_at = now() WHERE tg_id = $2;",
            phone,
            tg_id,
        )


async def get_all_user_tg_ids() -> list[int]:
    async with pool().acquire() as conn:
        rows = await conn.fetch("SELECT tg_id FROM users;")
        return [r["tg_id"] for r in rows]


async def get_stats() -> dict[str, Any]:
    async with pool().acquire() as conn:
        total = await conn.fetchval("SELECT count(*) FROM users;")
        by_role = await conn.fetch(
            "SELECT role, count(*) AS c FROM users WHERE role IS NOT NULL GROUP BY role;"
        )
        by_lang = await conn.fetch(
            "SELECT language, count(*) AS c FROM users WHERE language IS NOT NULL GROUP BY language;"
        )
        with_phone = await conn.fetchval("SELECT count(*) FROM users WHERE phone IS NOT NULL;")
        return {
            "total": total,
            "by_role": {r["role"]: r["c"] for r in by_role},
            "by_lang": {r["language"]: r["c"] for r in by_lang},
            "with_phone": with_phone,
        }


# ---------------------------------------------------------------------------
# Form fields / posts (dynamic info shown per role, per language)
#
# A "post" = one form_fields row. Each post holds an ordered list of raw
# Telegram messages (field_posts) that the admin sent while composing it -
# any content type (text, photo, video, document, ...) is accepted, since we
# don't try to understand it: we just remember where it came from
# (source_chat_id/source_message_id) and replay it later with copy_message.
# ---------------------------------------------------------------------------

async def get_active_fields(role: str, language: str) -> list[dict]:
    """Posts for this role/language, each with its ordered list of messages."""
    query = """
        SELECT ff.id AS field_id, ff.sort_order,
               fp.source_chat_id, fp.source_message_id, fp.media_group_id, fp.sort_order AS item_order
        FROM form_fields ff
        JOIN field_posts fp ON fp.field_id = ff.id AND fp.language = $2
        WHERE ff.role = $1 AND ff.is_active = TRUE
        ORDER BY ff.sort_order ASC, ff.id ASC, fp.sort_order ASC;
    """
    async with pool().acquire() as conn:
        rows = await conn.fetch(query, role, language)

    posts: dict[int, dict] = {}
    for r in rows:
        post = posts.setdefault(r["field_id"], {"field_id": r["field_id"], "items": []})
        post["items"].append({
            "chat_id": r["source_chat_id"],
            "message_id": r["source_message_id"],
            "media_group_id": r["media_group_id"],
        })
    return list(posts.values())


async def get_fields_for_role(role: str) -> list[asyncpg.Record]:
    """All posts for a role, with per-language item counts and a preview of
    the first message's text/caption (for admin management)."""
    query = """
        SELECT
            ff.id,
            ff.sort_order,
            (SELECT count(*) FROM field_posts WHERE field_id = ff.id AND language = 'uz') AS count_uz,
            (SELECT count(*) FROM field_posts WHERE field_id = ff.id AND language = 'ru') AS count_ru,
            (SELECT preview_text FROM field_posts
                WHERE field_id = ff.id AND language = 'uz' ORDER BY sort_order ASC LIMIT 1) AS preview_uz,
            (SELECT preview_text FROM field_posts
                WHERE field_id = ff.id AND language = 'ru' ORDER BY sort_order ASC LIMIT 1) AS preview_ru
        FROM form_fields ff
        WHERE ff.role = $1
        ORDER BY ff.sort_order ASC, ff.id ASC;
    """
    async with pool().acquire() as conn:
        return await conn.fetch(query, role)


async def create_post(role: str, language: str, items: list[dict]) -> int:
    """Save a freshly-collected post: `items` is an ordered list of
    {"chat_id", "message_id", "preview"} dicts, one per message the admin sent."""
    async with pool().acquire() as conn:
        async with conn.transaction():
            next_order = await conn.fetchval(
                "SELECT COALESCE(MAX(sort_order), 0) + 1 FROM form_fields WHERE role = $1;",
                role,
            )
            field_id = await conn.fetchval(
                """
                INSERT INTO form_fields (role, field_key, sort_order)
                VALUES ($1, 'post', $2)
                RETURNING id;
                """,
                role,
                next_order,
            )
            for idx, item in enumerate(items):
                await conn.execute(
                    """
                    INSERT INTO field_posts
                        (field_id, language, source_chat_id, source_message_id,
                         media_group_id, preview_text, sort_order)
                    VALUES ($1, $2, $3, $4, $5, $6, $7);
                    """,
                    field_id,
                    language,
                    item["chat_id"],
                    item["message_id"],
                    item.get("media_group_id"),
                    item.get("preview"),
                    idx,
                )
            return field_id


async def get_field_role(field_id: int) -> Optional[str]:
    async with pool().acquire() as conn:
        return await conn.fetchval("SELECT role FROM form_fields WHERE id = $1;", field_id)


async def delete_form_field(field_id: int) -> None:
    async with pool().acquire() as conn:
        await conn.execute("DELETE FROM form_fields WHERE id = $1;", field_id)


# ---------------------------------------------------------------------------
# User answers
# ---------------------------------------------------------------------------

async def save_answer(user_id: int, field_id: int, answer: str) -> None:
    query = """
        INSERT INTO user_answers (user_id, field_id, answer)
        VALUES ($1, $2, $3)
        ON CONFLICT (user_id, field_id) DO UPDATE SET answer = EXCLUDED.answer, created_at = now();
    """
    async with pool().acquire() as conn:
        await conn.execute(query, user_id, field_id, answer)


async def get_user_answers(user_id: int, language: str) -> list[asyncpg.Record]:
    query = """
        SELECT fft.label, ua.answer
        FROM user_answers ua
        JOIN form_fields ff ON ff.id = ua.field_id
        JOIN form_field_translations fft ON fft.field_id = ff.id AND fft.language = $2
        WHERE ua.user_id = $1
        ORDER BY ff.sort_order ASC, ff.id ASC;
    """
    async with pool().acquire() as conn:
        return await conn.fetch(query, user_id, language)


# ---------------------------------------------------------------------------
# Channels
# ---------------------------------------------------------------------------

async def get_active_channel(purpose: str = "leads") -> Optional[asyncpg.Record]:
    async with pool().acquire() as conn:
        return await conn.fetchrow(
            "SELECT * FROM channels WHERE purpose = $1 AND is_active = TRUE ORDER BY id DESC LIMIT 1;",
            purpose,
        )


async def add_channel(chat_id: int, title: str, added_by: int, purpose: str = "leads") -> None:
    async with pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute("UPDATE channels SET is_active = FALSE WHERE purpose = $1;", purpose)
            await conn.execute(
                """
                INSERT INTO channels (chat_id, title, added_by, purpose, is_active)
                VALUES ($1, $2, $3, $4, TRUE);
                """,
                chat_id,
                title,
                added_by,
                purpose,
            )


async def remove_active_channel(purpose: str = "leads") -> None:
    async with pool().acquire() as conn:
        await conn.execute(
            "UPDATE channels SET is_active = FALSE WHERE purpose = $1 AND is_active = TRUE;",
            purpose,
        )


# ---------------------------------------------------------------------------
# Broadcasts
# ---------------------------------------------------------------------------

async def add_broadcast(text: str, created_by: int, photo_file_id: str | None = None) -> int:
    async with pool().acquire() as conn:
        return await conn.fetchval(
            "INSERT INTO broadcasts (text, created_by, photo_file_id) VALUES ($1, $2, $3) RETURNING id;",
            text,
            created_by,
            photo_file_id,
        )


async def list_broadcasts(limit: int = 10) -> list[asyncpg.Record]:
    async with pool().acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM broadcasts ORDER BY id DESC LIMIT $1;", limit
        )


async def get_broadcast(broadcast_id: int) -> Optional[asyncpg.Record]:
    async with pool().acquire() as conn:
        return await conn.fetchrow("SELECT * FROM broadcasts WHERE id = $1;", broadcast_id)


async def delete_broadcast(broadcast_id: int) -> None:
    async with pool().acquire() as conn:
        await conn.execute("DELETE FROM broadcasts WHERE id = $1;", broadcast_id)


async def mark_broadcast_sent(broadcast_id: int, sent_count: int) -> None:
    async with pool().acquire() as conn:
        await conn.execute(
            "UPDATE broadcasts SET sent_at = now(), sent_count = $2 WHERE id = $1;",
            broadcast_id,
            sent_count,
        )
