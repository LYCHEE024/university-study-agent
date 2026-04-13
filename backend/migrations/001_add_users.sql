-- Migration: Add users table and user_id to existing tables
-- Run this with: psql -d university_study_agent -f migrations/001_add_users.sql

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR PRIMARY KEY,
    email VARCHAR UNIQUE,
    phone VARCHAR UNIQUE,
    wechat_openid VARCHAR UNIQUE,
    password_hash VARCHAR,
    username VARCHAR UNIQUE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    subscription_tier VARCHAR NOT NULL DEFAULT 'free'
);

-- Create indexes for users table
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone);
CREATE INDEX IF NOT EXISTS idx_users_wechat_openid ON users(wechat_openid);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

-- Add user_id to uploaded_files table
ALTER TABLE uploaded_files ADD COLUMN IF NOT EXISTS user_id VARCHAR;
CREATE INDEX IF NOT EXISTS idx_uploaded_files_user_id ON uploaded_files(user_id);

-- Add user_id to comprehensive_learning_docs table
ALTER TABLE comprehensive_learning_docs ADD COLUMN IF NOT EXISTS user_id VARCHAR;
CREATE INDEX IF NOT EXISTS idx_comprehensive_learning_docs_user_id ON comprehensive_learning_docs(user_id);

-- Add user_id to chat_sessions table
ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS user_id VARCHAR;
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id ON chat_sessions(user_id);

-- Print success message
SELECT 'Migration completed successfully!' AS status;
