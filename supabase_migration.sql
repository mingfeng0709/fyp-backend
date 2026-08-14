-- ============================================================
-- Supabase Migration Script for Hate Speech Chat App
-- Run this in the Supabase SQL Editor (Dashboard > SQL Editor > New query)
-- ============================================================

-- Enable the required extensions (if not already enabled)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- Table: users
-- ============================================================
CREATE TABLE IF NOT EXISTS public.users (
    id BIGSERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_users_email ON public.users (email);
CREATE INDEX IF NOT EXISTS ix_users_id ON public.users (id);

-- ============================================================
-- Table: chatrooms
-- ============================================================
CREATE TABLE IF NOT EXISTS public.chatrooms (
    id BIGSERIAL PRIMARY KEY,
    user1_id BIGINT NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    user2_id BIGINT NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_chatroom_users UNIQUE (user1_id, user2_id),
    CONSTRAINT chk_chatroom_users_different CHECK (user1_id <> user2_id)
);

CREATE INDEX IF NOT EXISTS ix_chatrooms_user1_id ON public.chatrooms (user1_id);
CREATE INDEX IF NOT EXISTS ix_chatrooms_user2_id ON public.chatrooms (user2_id);
CREATE INDEX IF NOT EXISTS ix_chatrooms_id ON public.chatrooms (id);

-- ============================================================
-- Table: messages
-- ============================================================
CREATE TABLE IF NOT EXISTS public.messages (
    id BIGSERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    flagged BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    chatroom_id BIGINT NOT NULL REFERENCES public.chatrooms (id) ON DELETE CASCADE,
    sender_id BIGINT NOT NULL REFERENCES public.users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_messages_chatroom_id ON public.messages (chatroom_id);
CREATE INDEX IF NOT EXISTS ix_messages_sender_id ON public.messages (sender_id);
CREATE INDEX IF NOT EXISTS ix_messages_id ON public.messages (id);
CREATE INDEX IF NOT EXISTS ix_messages_flagged ON public.messages (flagged) WHERE flagged = false;

-- ============================================================
-- Table: moderation_logs
-- ============================================================
CREATE TABLE IF NOT EXISTS public.moderation_logs (
    id BIGSERIAL PRIMARY KEY,
    message_content TEXT NOT NULL,
    predicted_label VARCHAR(50) NOT NULL,
    confidence_score FLOAT NOT NULL DEFAULT 0.0,
    blocked BOOLEAN NOT NULL DEFAULT false,
    sender_id BIGINT NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    chatroom_id BIGINT REFERENCES public.chatrooms (id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_moderation_logs_sender_id ON public.moderation_logs (sender_id);
CREATE INDEX IF NOT EXISTS ix_moderation_logs_chatroom_id ON public.moderation_logs (chatroom_id);
CREATE INDEX IF NOT EXISTS ix_moderation_logs_id ON public.moderation_logs (id);
CREATE INDEX IF NOT EXISTS ix_moderation_logs_created_at ON public.moderation_logs (created_at DESC);

-- ============================================================
-- Enable Row Level Security (RLS) on tables
-- Note: For a server-side FastAPI app that uses the PostgreSQL
-- connection string (service role), RLS can be disabled or policies
-- added. If you use the anon key directly from the client, you MUST
-- enable RLS and add policies.
-- ============================================================

-- For server-side FastAPI usage with the direct Postgres connection,
-- we can keep RLS disabled. Uncomment the following if you enable it:
-- ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE public.chatrooms ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE public.moderation_logs ENABLE ROW LEVEL SECURITY;

-- ============================================================
-- Optional: Seed demo users
-- Password for all demo users: "Password123" (bcrypt hashed)
-- NOTE: The actual hashes below are placeholder bcrypt hashes.
-- The FastAPI seed service will create users with correct hashes
-- on startup. You don't need to run this manually.
-- ============================================================
-- INSERT INTO public.users (email, password_hash)
-- VALUES
--     ('alice@example.com', '<bcrypt-hash-placeholder>'),
--     ('bob@example.com', '<bcrypt-hash-placeholder>'),
--     ('charlie@example.com', '<bcrypt-hash-placeholder>');