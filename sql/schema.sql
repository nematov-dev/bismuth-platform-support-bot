-- Bismuth Platform Bot - PostgreSQL schema
-- Run automatically on bot startup (bot/database.py -> init_db), or manually:
--   psql "$DATABASE_URL" -f sql/schema.sql

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    tg_id           BIGINT UNIQUE NOT NULL,
    username        VARCHAR(255),
    full_name       VARCHAR(255),
    language        VARCHAR(2) CHECK (language IN ('uz', 'ru')),
    role            VARCHAR(20) CHECK (role IN ('entrepreneur', 'declarant')),
    phone           VARCHAR(30),
    created_at      TIMESTAMP NOT NULL DEFAULT now(),
    contact_sent_at TIMESTAMP
);

-- Dynamic form fields (per role). Labels are stored separately per language
-- so admin can add/edit/remove uz and ru texts independently.
CREATE TABLE IF NOT EXISTS form_fields (
    id          SERIAL PRIMARY KEY,
    role        VARCHAR(20) NOT NULL CHECK (role IN ('entrepreneur', 'declarant')),
    field_key   VARCHAR(150) NOT NULL,
    sort_order  INT NOT NULL DEFAULT 0,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);

-- Legacy: label is either plain text, or the caption of a photo "post" (photo_file_id set).
-- Superseded by field_posts below, which supports any number of messages of any
-- content type per post. Left in place so older installs don't lose data on upgrade.
CREATE TABLE IF NOT EXISTS form_field_translations (
    id             SERIAL PRIMARY KEY,
    field_id       INT NOT NULL REFERENCES form_fields(id) ON DELETE CASCADE,
    language       VARCHAR(2) NOT NULL CHECK (language IN ('uz', 'ru')),
    label          TEXT NOT NULL,
    photo_file_id  VARCHAR(255),
    UNIQUE (field_id, language)
);

-- Safe to re-run: adds the column if this table already existed before
-- photo "posts" were supported.
ALTER TABLE form_field_translations ADD COLUMN IF NOT EXISTS photo_file_id VARCHAR(255);

-- One "post" (form_fields row) can contain any number of messages, of any
-- Telegram content type (text, photo, video, document, ...). Each message is
-- referenced by where the admin originally sent it (source_chat_id/message_id)
-- so it can be replayed to users later via bot.copy_message - no need to
-- understand or re-implement every possible content type ourselves.
CREATE TABLE IF NOT EXISTS field_posts (
    id                 SERIAL PRIMARY KEY,
    field_id           INT NOT NULL REFERENCES form_fields(id) ON DELETE CASCADE,
    language           VARCHAR(2) NOT NULL CHECK (language IN ('uz', 'ru')),
    source_chat_id     BIGINT NOT NULL,
    source_message_id  BIGINT NOT NULL,
    media_group_id     VARCHAR(64),
    preview_text       TEXT,
    sort_order         INT NOT NULL DEFAULT 0,
    created_at         TIMESTAMP NOT NULL DEFAULT now()
);

-- Safe to re-run: adds the column if this table already existed before
-- media-group (album) grouping was tracked, so several photos sent together
-- by the admin can be replayed to users as one album instead of separately.
ALTER TABLE field_posts ADD COLUMN IF NOT EXISTS media_group_id VARCHAR(64);

CREATE INDEX IF NOT EXISTS idx_field_posts_field_lang ON field_posts(field_id, language, sort_order);

CREATE TABLE IF NOT EXISTS user_answers (
    id         SERIAL PRIMARY KEY,
    user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field_id   INT NOT NULL REFERENCES form_fields(id) ON DELETE CASCADE,
    answer     TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (user_id, field_id)
);

-- Telegram channel(s) the bot posts to. `purpose` distinguishes the two
-- independent destinations: 'leads' (contact/phone submissions) and
-- 'new_members' (notification when a brand-new user starts the bot).
CREATE TABLE IF NOT EXISTS channels (
    id         SERIAL PRIMARY KEY,
    chat_id    BIGINT NOT NULL,
    title      VARCHAR(255),
    purpose    VARCHAR(20) NOT NULL DEFAULT 'leads' CHECK (purpose IN ('leads', 'new_members')),
    is_active  BOOLEAN NOT NULL DEFAULT TRUE,
    added_by   BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- Safe to re-run: adds the column if this table already existed before
-- the 'purpose' concept was introduced.
ALTER TABLE channels ADD COLUMN IF NOT EXISTS purpose VARCHAR(20) NOT NULL DEFAULT 'leads';

-- Broadcast messages managed from the admin panel (add / delete / send).
-- A broadcast is either plain text, or a photo with a caption (photo_file_id set).
CREATE TABLE IF NOT EXISTS broadcasts (
    id              SERIAL PRIMARY KEY,
    text            TEXT NOT NULL,
    photo_file_id   VARCHAR(255),
    created_by      BIGINT,
    created_at      TIMESTAMP NOT NULL DEFAULT now(),
    sent_at         TIMESTAMP,
    sent_count      INT NOT NULL DEFAULT 0
);

-- Safe to re-run: adds the column if this table already existed before
-- photo broadcasts were supported.
ALTER TABLE broadcasts ADD COLUMN IF NOT EXISTS photo_file_id VARCHAR(255);

CREATE INDEX IF NOT EXISTS idx_form_fields_role ON form_fields(role, is_active, sort_order);
CREATE INDEX IF NOT EXISTS idx_user_answers_user ON user_answers(user_id);
CREATE INDEX IF NOT EXISTS idx_users_tg_id ON users(tg_id);
