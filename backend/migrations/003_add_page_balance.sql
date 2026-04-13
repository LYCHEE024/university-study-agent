-- Migration: Add page balance columns to users table
-- Date: 2026-03-24
-- Description: Add page_balance, total_pages_used, total_pages_purchased columns
-- These columns were defined in the ORM model but never added to the database.

ALTER TABLE users ADD COLUMN IF NOT EXISTS page_balance INTEGER NOT NULL DEFAULT 30;
ALTER TABLE users ADD COLUMN IF NOT EXISTS total_pages_used INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS total_pages_purchased INTEGER NOT NULL DEFAULT 0;

-- Verify
SELECT column_name, data_type, column_default
FROM information_schema.columns
WHERE table_name = 'users' AND column_name IN ('page_balance', 'total_pages_used', 'total_pages_purchased');
