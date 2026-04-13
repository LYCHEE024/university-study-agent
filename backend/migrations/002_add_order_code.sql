-- Migration: Add order_code column to orders table
-- Date: 2026-03-22
-- Description: Short code for matching Alipay payments to orders

-- Add order_code column
ALTER TABLE orders ADD COLUMN IF NOT EXISTS order_code VARCHAR(6);

-- Make upload_id nullable (page-purchase orders don't have an upload)
ALTER TABLE orders ALTER COLUMN upload_id DROP NOT NULL;

-- Index for fast lookup by order_code
CREATE INDEX IF NOT EXISTS idx_orders_order_code ON orders(order_code);
