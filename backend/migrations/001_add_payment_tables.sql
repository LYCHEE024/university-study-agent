-- Migration: Add payment system tables
-- Date: 2026-03-04
-- Description: Orders, free trials, payment methods

-- ============================================
-- 1. Add admin field to users table
-- ============================================
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_admin BOOLEAN DEFAULT FALSE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS admin_notes TEXT;

-- Make lyzgyh97@icloud.com an admin
UPDATE users
SET is_admin = TRUE, admin_notes = 'Founder - unlimited free access'
WHERE email = 'lyzgyh97@icloud.com';

-- ============================================
-- 2. Orders table
-- ============================================
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(64) UNIQUE NOT NULL,
    user_id VARCHAR(64) NOT NULL,
    upload_id VARCHAR(64) NOT NULL,

    -- Pricing
    amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    page_count INTEGER NOT NULL,
    is_free_trial BOOLEAN DEFAULT FALSE,
    is_admin_free BOOLEAN DEFAULT FALSE,  -- Admin免费生成

    -- Payment
    payment_method VARCHAR(20),  -- 'wechat', 'alipay', 'free_trial', 'admin_free'
    payment_status VARCHAR(20) DEFAULT 'pending',
    -- Status: pending, user_claimed_paid, verified, failed, refunded, expired

    -- Manual verification
    user_claimed_paid_at TIMESTAMP,
    verified_by_admin BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMP,
    admin_user_id VARCHAR(64),
    admin_notes TEXT,

    -- User transaction info
    user_transaction_note TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,

    -- Generation tracking
    generation_started BOOLEAN DEFAULT FALSE,
    generation_completed BOOLEAN DEFAULT FALSE,
    doc_id VARCHAR(64),

    -- Indexes
    CONSTRAINT orders_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT orders_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES uploaded_files(upload_id)
);

CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id);
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(payment_status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);

-- ============================================
-- 3. Free trial tracking
-- ============================================
CREATE TABLE IF NOT EXISTS user_free_trials (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(64) UNIQUE NOT NULL,
    trial_used BOOLEAN DEFAULT FALSE,
    trial_order_id VARCHAR(64),
    trial_upload_id VARCHAR(64),
    trial_page_count INTEGER,
    used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT user_free_trials_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_user_free_trials_user_id ON user_free_trials(user_id);

-- ============================================
-- 4. Payment methods (QR codes)
-- ============================================
CREATE TABLE IF NOT EXISTS payment_methods (
    id SERIAL PRIMARY KEY,
    method_type VARCHAR(20) NOT NULL,  -- 'wechat', 'alipay'
    qr_code_image_url VARCHAR(512),
    account_name VARCHAR(128),
    account_info TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_payment_methods_active ON payment_methods(is_active, display_order);

-- Insert default payment methods (update QR code URLs later)
INSERT INTO payment_methods (method_type, qr_code_image_url, account_name, is_active, display_order)
VALUES
    ('wechat', '/qr-codes/wechat-pay.png', 'Magic Learning', TRUE, 1),
    ('alipay', '/qr-codes/alipay.png', 'Magic Learning', TRUE, 2)
ON CONFLICT DO NOTHING;

-- ============================================
-- 5. Payment transactions log
-- ============================================
CREATE TABLE IF NOT EXISTS payment_transactions (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(64) NOT NULL,
    transaction_id VARCHAR(128),
    amount DECIMAL(10, 2),
    payment_method VARCHAR(20),
    status VARCHAR(20),

    -- For future WeChat Pay API
    callback_data JSON,
    callback_signature VARCHAR(128),
    callback_verified BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT payment_transactions_order_id_fkey FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE INDEX IF NOT EXISTS idx_payment_transactions_order_id ON payment_transactions(order_id);
CREATE INDEX IF NOT EXISTS idx_payment_transactions_transaction_id ON payment_transactions(transaction_id);

-- ============================================
-- Migration complete
-- ============================================
