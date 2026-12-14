# Simple Payment System - Manual QR Code + Free Trial
## Launch-Ready Implementation (No Business License Needed)

**Strategy**: Start simple, upgrade later
**Pricing**: ¥29.9 for 200 pages
**Free Trial**: First 100 pages free for new users
**Payment**: Manual WeChat/Alipay QR code verification

---

## Phase 1: Manual QR Code System (THIS WEEK)

### How It Works

```
New User Registers
        ↓
Free Trial: First 100 pages FREE
        ↓
User uploads 100-page file → Generation starts automatically
        ↓

User uploads 200-page file
        ↓
System: "这份文件200页，需支付 ¥29.9"
        ↓
User clicks "支付 ¥29.9"
        ↓
Payment page shows YOUR WeChat/Alipay QR codes
        ↓
User scans QR code with phone → pays ¥29.9
        ↓
User clicks "我已支付" (I've paid)
        ↓
YOU receive notification via WeChat/Alipay
        ↓
YOU check transaction record (takes 30 seconds)
        ↓
YOU click "确认收款" in admin panel
        ↓
System starts generation automatically
        ↓
User receives Magic Learning
```

### Advantages
- ✅ Launch TODAY (no waiting for approvals)
- ✅ Zero payment fees (100% of ¥29.9 goes to you)
- ✅ No business license needed
- ✅ Simple to implement
- ✅ Works for 10-50 orders/day

### Disadvantages
- ❌ Manual verification (you need to check payments)
- ❌ 5-10 minute delay
- ❌ Requires monitoring during business hours

---

## 1. Pricing Structure

### Updated Pricing (Based on Real Costs)

| User Type | Pages | Price | Your Cost | Profit | What They Get |
|-----------|-------|-------|-----------|--------|---------------|
| **新用户 (New)** | 100 | **免费** | ¥6.7 | -¥6.7 | Free trial |
| 标准 | 200 | **¥29.9** | ¥13.4 | ¥16.5 | Full access |
| 专业 | 300 | ¥49.9 | ¥20 | ¥29.9 | Priority |
| 学霸 | 500 | ¥79.9 | ¥33.5 | ¥46.4 | Unlimited |

### Free Trial Rules

```
New User Registration → First Upload FREE

Rules:
1. Maximum 100 pages (automatically limited)
2. One-time per email/account
3. Must verify email
4. Auto-starts generation immediately
5. No payment required

If file > 100 pages:
- Option A: Process first 100 pages free
- Option B: Show: "免费试用最多100页，完整200页需支付 ¥29.9"
```

---

## 2. Database Schema

```sql
-- Orders table
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(64) UNIQUE NOT NULL,
    user_id VARCHAR(64) REFERENCES users(id),
    upload_id VARCHAR(64) REFERENCES uploaded_files(upload_id),

    -- Pricing
    amount DECIMAL(10, 2) NOT NULL,  -- 29.90, 0.00 for free trial
    page_count INTEGER NOT NULL,
    is_free_trial BOOLEAN DEFAULT FALSE,

    -- Payment
    payment_method VARCHAR(20),  -- 'wechat', 'alipay', 'free_trial'
    payment_status VARCHAR(20) DEFAULT 'pending',
    -- Status: pending, user_claimed_paid, verified, failed, refunded

    -- Manual verification
    user_claimed_paid_at TIMESTAMP,  -- When user clicked "我已支付"
    verified_by_admin BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMP,
    admin_user_id VARCHAR(64),  -- Which admin verified
    admin_notes TEXT,

    -- Transaction info (user can provide)
    user_transaction_note TEXT,  -- User's note: last 4 digits, time, etc.

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,  -- 2 hour expiry for paid orders

    -- Generation tracking
    generation_started BOOLEAN DEFAULT FALSE,
    doc_id VARCHAR(64),

    INDEX idx_order_id (order_id),
    INDEX idx_user_id (user_id),
    INDEX idx_status (payment_status)
);

-- Free trial tracking
CREATE TABLE user_free_trials (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(64) UNIQUE REFERENCES users(id),
    trial_used BOOLEAN DEFAULT FALSE,
    trial_order_id VARCHAR(64),
    trial_upload_id VARCHAR(64),
    trial_page_count INTEGER,
    used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_user_id (user_id)
);

-- Payment QR codes (your personal QR codes)
CREATE TABLE payment_methods (
    id SERIAL PRIMARY KEY,
    method_type VARCHAR(20) NOT NULL,  -- 'wechat', 'alipay'
    qr_code_image_url VARCHAR(512),  -- Path to QR code image
    account_name VARCHAR(128),  -- Your account name
    account_info TEXT,  -- Additional info
    is_active BOOLEAN DEFAULT TRUE,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## 3. Backend Implementation

### A. Order Service

**File**: `app/services/order_service.py`

```python
"""
Order creation and management service
"""
from sqlalchemy.orm import Session
from decimal import Decimal
from datetime import datetime, timedelta
import uuid

from app.db.models import Order, UserFreeTrial, PaymentMethod
from app.models.user import User

class OrderService:

    def calculate_price(self, page_count: int) -> Decimal:
        """Calculate price based on page count"""
        if page_count <= 100:
            return Decimal('14.90')
        elif page_count <= 200:
            return Decimal('29.90')
        elif page_count <= 300:
            return Decimal('49.90')
        elif page_count <= 500:
            return Decimal('79.90')
        else:
            # For very large files
            return Decimal('99.90')

    def check_free_trial_eligibility(self, user_id: str, db: Session) -> dict:
        """
        Check if user is eligible for free trial

        Returns:
        {
            "eligible": True/False,
            "reason": "explanation",
            "max_pages": 100
        }
        """
        free_trial = db.query(UserFreeTrial).filter(
            UserFreeTrial.user_id == user_id
        ).first()

        if not free_trial:
            # New user - eligible!
            return {
                "eligible": True,
                "reason": "新用户首次免费生成",
                "max_pages": 100
            }

        if free_trial.trial_used:
            return {
                "eligible": False,
                "reason": "您已使用过免费试用",
                "max_pages": 0
            }

        return {
            "eligible": True,
            "reason": "首次免费生成",
            "max_pages": 100
        }

    def create_free_trial_order(
        self,
        user_id: str,
        upload_id: str,
        page_count: int,
        db: Session
    ) -> Order:
        """
        Create free trial order
        """
        # Limit to 100 pages
        actual_pages = min(page_count, 100)

        order_id = f"FREE-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

        # Create order
        order = Order(
            order_id=order_id,
            user_id=user_id,
            upload_id=upload_id,
            amount=Decimal('0.00'),
            page_count=actual_pages,
            is_free_trial=True,
            payment_method='free_trial',
            payment_status='verified',  # Auto-verified for free trial
            verified_by_admin=True,
            verified_at=datetime.now(),
            generation_started=False
        )
        db.add(order)

        # Mark trial as used
        free_trial = db.query(UserFreeTrial).filter(
            UserFreeTrial.user_id == user_id
        ).first()

        if not free_trial:
            free_trial = UserFreeTrial(user_id=user_id)
            db.add(free_trial)

        free_trial.trial_used = True
        free_trial.trial_order_id = order_id
        free_trial.trial_upload_id = upload_id
        free_trial.trial_page_count = actual_pages
        free_trial.used_at = datetime.now()

        db.commit()
        db.refresh(order)

        return order

    def create_paid_order(
        self,
        user_id: str,
        upload_id: str,
        page_count: int,
        payment_method: str,
        db: Session
    ) -> Order:
        """
        Create paid order
        """
        amount = self.calculate_price(page_count)
        order_id = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

        order = Order(
            order_id=order_id,
            user_id=user_id,
            upload_id=upload_id,
            amount=amount,
            page_count=page_count,
            is_free_trial=False,
            payment_method=payment_method,
            payment_status='pending',
            expires_at=datetime.now() + timedelta(hours=2),
            generation_started=False
        )

        db.add(order)
        db.commit()
        db.refresh(order)

        return order

    def user_claim_payment(
        self,
        order_id: str,
        transaction_note: str,
        db: Session
    ) -> Order:
        """
        User claims they have paid
        """
        order = db.query(Order).filter(Order.order_id == order_id).first()

        if not order:
            raise ValueError("Order not found")

        if order.payment_status != 'pending':
            raise ValueError("Order is not in pending state")

        order.payment_status = 'user_claimed_paid'
        order.user_claimed_paid_at = datetime.now()
        order.user_transaction_note = transaction_note

        db.commit()
        db.refresh(order)

        # TODO: Send notification to admin
        # send_admin_notification(order)

        return order

    def verify_payment(
        self,
        order_id: str,
        verified: bool,
        admin_user_id: str,
        admin_notes: str,
        db: Session
    ) -> Order:
        """
        Admin verifies payment
        """
        order = db.query(Order).filter(Order.order_id == order_id).first()

        if not order:
            raise ValueError("Order not found")

        if verified:
            order.payment_status = 'verified'
            order.verified_by_admin = True
            order.verified_at = datetime.now()
            order.admin_user_id = admin_user_id
            order.admin_notes = admin_notes

            # TODO: Trigger generation
            # trigger_generation(order.upload_id, order.order_id)
        else:
            order.payment_status = 'failed'
            order.admin_notes = admin_notes

        db.commit()
        db.refresh(order)

        return order
```

### B. API Endpoints

**File**: `app/api/endpoints/orders.py`

```python
"""
Order API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.db.base import get_db
from app.db.models import Order, PaymentMethod
from app.services.order_service import OrderService
from app.api.deps import get_current_user, get_current_admin
from pydantic import BaseModel

router = APIRouter()
order_service = OrderService()

class OrderCreateRequest(BaseModel):
    upload_id: str
    page_count: int
    payment_method: str = 'wechat'  # 'wechat' or 'alipay'

class OrderResponse(BaseModel):
    order_id: str
    amount: float
    page_count: int
    is_free_trial: bool
    payment_status: str
    payment_methods: List[dict] = []  # Available payment methods (QR codes)
    expires_at: str = None
    message: str = ""

class ClaimPaymentRequest(BaseModel):
    transaction_note: str = ""  # Optional: last 4 digits, time, etc.

class VerifyPaymentRequest(BaseModel):
    verified: bool
    admin_notes: str = ""


@router.post("/check-eligibility")
async def check_free_trial(
    upload_id: str,
    page_count: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check if user is eligible for free trial

    Response:
    {
        "eligible": true,
        "max_pages": 100,
        "reason": "新用户首次免费生成",
        "estimated_price": 29.9
    }
    """
    eligibility = order_service.check_free_trial_eligibility(current_user.id, db)
    estimated_price = float(order_service.calculate_price(page_count))

    return {
        **eligibility,
        "estimated_price": estimated_price
    }


@router.post("/create", response_model=OrderResponse)
async def create_order(
    request: OrderCreateRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create order (free trial or paid)
    """
    # Check free trial eligibility
    eligibility = order_service.check_free_trial_eligibility(current_user.id, db)

    # If eligible and page count <= 100, create free trial order
    if eligibility['eligible'] and request.page_count <= 100:
        order = order_service.create_free_trial_order(
            user_id=current_user.id,
            upload_id=request.upload_id,
            page_count=request.page_count,
            db=db
        )

        return OrderResponse(
            order_id=order.order_id,
            amount=0.0,
            page_count=order.page_count,
            is_free_trial=True,
            payment_status='verified',
            message="免费试用！正在生成中..."
        )

    # Create paid order
    order = order_service.create_paid_order(
        user_id=current_user.id,
        upload_id=request.upload_id,
        page_count=request.page_count,
        payment_method=request.payment_method,
        db=db
    )

    # Get available payment methods (QR codes)
    payment_methods = db.query(PaymentMethod).filter(
        PaymentMethod.is_active == True
    ).order_by(PaymentMethod.display_order).all()

    methods_data = [
        {
            "type": pm.method_type,
            "qr_code_url": pm.qr_code_image_url,
            "account_name": pm.account_name
        }
        for pm in payment_methods
    ]

    return OrderResponse(
        order_id=order.order_id,
        amount=float(order.amount),
        page_count=order.page_count,
        is_free_trial=False,
        payment_status='pending',
        payment_methods=methods_data,
        expires_at=order.expires_at.isoformat(),
        message=f"请支付 ¥{order.amount}"
    )


@router.post("/orders/{order_id}/claim-payment")
async def claim_payment(
    order_id: str,
    request: ClaimPaymentRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    User claims they have paid
    """
    try:
        order = order_service.user_claim_payment(
            order_id=order_id,
            transaction_note=request.transaction_note,
            db=db
        )

        return {
            "success": True,
            "message": "已收到您的支付确认，管理员正在核实，请稍候...",
            "order_id": order.order_id,
            "status": order.payment_status
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/orders/{order_id}/status")
async def get_order_status(
    order_id: str,
    db: Session = Depends(get_db)
):
    """
    Get order status (public endpoint, no auth needed for polling)
    """
    order = db.query(Order).filter(Order.order_id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "order_id": order.order_id,
        "payment_status": order.payment_status,
        "amount": float(order.amount),
        "is_free_trial": order.is_free_trial,
        "generation_started": order.generation_started,
        "doc_id": order.doc_id,
        "created_at": order.created_at.isoformat(),
        "verified_at": order.verified_at.isoformat() if order.verified_at else None
    }


# ============ ADMIN ENDPOINTS ============

@router.get("/admin/orders/pending")
async def get_pending_orders(
    admin_user = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Get all pending payment verifications (admin only)
    """
    orders = db.query(Order).filter(
        Order.payment_status == 'user_claimed_paid'
    ).order_by(Order.user_claimed_paid_at.desc()).all()

    return {
        "pending_count": len(orders),
        "orders": [
            {
                "order_id": o.order_id,
                "user_id": o.user_id,
                "amount": float(o.amount),
                "page_count": o.page_count,
                "payment_method": o.payment_method,
                "created_at": o.created_at.isoformat(),
                "user_claimed_at": o.user_claimed_paid_at.isoformat(),
                "user_note": o.user_transaction_note,
                "upload_id": o.upload_id
            }
            for o in orders
        ]
    }


@router.post("/admin/orders/{order_id}/verify")
async def verify_payment_admin(
    order_id: str,
    request: VerifyPaymentRequest,
    admin_user = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Admin verifies payment
    """
    try:
        order = order_service.verify_payment(
            order_id=order_id,
            verified=request.verified,
            admin_user_id=admin_user.id,
            admin_notes=request.admin_notes,
            db=db
        )

        return {
            "success": True,
            "order_id": order.order_id,
            "status": order.payment_status,
            "message": "支付已确认，生成已开始" if request.verified else "支付被拒绝"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

---

## 4. Frontend Implementation

### A. Payment Page

**File**: `frontend/app/payment/[orderId]/page.tsx`

```typescript
'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Image from 'next/image';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function PaymentPage() {
  const params = useParams();
  const router = useRouter();
  const orderId = params.orderId as string;

  const [order, setOrder] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [claiming, setClaiming] = useState(false);
  const [selectedMethod, setSelectedMethod] = useState<string>('wechat');

  useEffect(() => {
    fetchOrderStatus();

    // Poll every 5 seconds
    const interval = setInterval(fetchOrderStatus, 5000);
    return () => clearInterval(interval);
  }, [orderId]);

  async function fetchOrderStatus() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/orders/${orderId}/status`);
      const data = await response.json();
      setOrder(data);
      setLoading(false);

      // If verified, redirect to generation
      if (data.payment_status === 'verified' && data.doc_id) {
        router.push(`/study/${data.doc_id}`);
      }
    } catch (error) {
      console.error('Failed to fetch order:', error);
      setLoading(false);
    }
  }

  async function handleClaimPayment() {
    setClaiming(true);
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/orders/${orderId}/claim-payment`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ transaction_note: '' })
        }
      );

      if (response.ok) {
        alert('已收到您的支付确认！管理员正在核实，请稍候...');
        fetchOrderStatus();
      }
    } catch (error) {
      alert('提交失败，请重试');
    } finally {
      setClaiming(false);
    }
  }

  if (loading) {
    return <div className="flex justify-center items-center min-h-screen">
      <div className="text-xl">加载中...</div>
    </div>;
  }

  // Free trial success
  if (order?.is_free_trial) {
    return <div className="min-h-screen bg-gradient-to-br from-purple-50 to-blue-50 flex items-center justify-center">
      <div className="bg-white rounded-2xl shadow-xl p-12 text-center max-w-md">
        <div className="text-7xl mb-6">🎉</div>
        <h1 className="text-4xl font-bold mb-4 text-purple-600">
          免费试用开始！
        </h1>
        <p className="text-gray-600 text-lg mb-8">
          正在为您生成魔法学习内容...
        </p>
        <button
          onClick={() => router.push('/tasks')}
          className="bg-purple-600 text-white px-8 py-4 rounded-lg text-lg hover:bg-purple-700 transition"
        >
          查看生成进度
        </button>
      </div>
    </div>;
  }

  // Payment verified
  if (order?.payment_status === 'verified') {
    return <div className="min-h-screen bg-gradient-to-br from-green-50 to-blue-50 flex items-center justify-center">
      <div className="bg-white rounded-2xl shadow-xl p-12 text-center max-w-md">
        <div className="text-7xl mb-6">✅</div>
        <h1 className="text-4xl font-bold mb-4 text-green-600">
          支付成功！
        </h1>
        <p className="text-gray-600 text-lg mb-8">
          正在为您生成魔法学习内容...
        </p>
        <button
          onClick={() => router.push('/tasks')}
          className="bg-green-600 text-white px-8 py-4 rounded-lg text-lg hover:bg-green-700 transition"
        >
          查看生成进度
        </button>
      </div>
    </div>;
  }

  // Waiting for verification
  if (order?.payment_status === 'user_claimed_paid') {
    return <div className="min-h-screen bg-gradient-to-br from-yellow-50 to-orange-50 flex items-center justify-center">
      <div className="bg-white rounded-2xl shadow-xl p-12 text-center max-w-md">
        <div className="text-7xl mb-6">⏳</div>
        <h1 className="text-3xl font-bold mb-4 text-orange-600">
          等待确认中...
        </h1>
        <p className="text-gray-600 text-lg mb-8">
          管理员正在核实您的支付，预计1-10分钟内完成
        </p>
        <div className="animate-pulse text-sm text-gray-500">
          自动刷新中...
        </div>
      </div>
    </div>;
  }

  // Payment pending - show QR codes
  const paymentMethods = [
    {
      type: 'wechat',
      name: '微信支付',
      icon: '💚',
      qr_code_url: '/qr-codes/wechat-pay.png'  // Your QR code
    },
    {
      type: 'alipay',
      name: '支付宝',
      icon: '💙',
      qr_code_url: '/qr-codes/alipay.png'  // Your QR code
    }
  ];

  const currentMethod = paymentMethods.find(m => m.type === selectedMethod);

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 to-blue-50 py-12 px-4">
      <div className="max-w-2xl mx-auto bg-white rounded-2xl shadow-2xl overflow-hidden">

        {/* Header */}
        <div className="bg-gradient-to-r from-purple-600 to-blue-600 text-white p-8 text-center">
          <h1 className="text-3xl font-bold mb-2">订单支付</h1>
          <p className="text-purple-100">Order Payment</p>
        </div>

        <div className="p-8">
          {/* Order details */}
          <div className="bg-gray-50 rounded-xl p-6 mb-8">
            <div className="flex justify-between items-center mb-3">
              <span className="text-gray-600">订单号</span>
              <span className="font-mono text-sm text-gray-800">{order?.order_id}</span>
            </div>
            <div className="flex justify-between items-center mb-3">
              <span className="text-gray-600">页数</span>
              <span className="font-semibold">{order?.page_count} 页</span>
            </div>
            <div className="h-px bg-gray-200 my-4"></div>
            <div className="flex justify-between items-center">
              <span className="text-xl font-semibold">支付金额</span>
              <span className="text-4xl font-bold text-purple-600">
                ¥{order?.amount?.toFixed(2)}
              </span>
            </div>
          </div>

          {/* Payment method selector */}
          <div className="mb-8">
            <p className="text-lg font-semibold mb-4 text-center">选择支付方式</p>
            <div className="flex gap-4 justify-center">
              {paymentMethods.map((method) => (
                <button
                  key={method.type}
                  onClick={() => setSelectedMethod(method.type)}
                  className={`flex-1 max-w-[200px] p-4 rounded-xl border-2 transition ${
                    selectedMethod === method.type
                      ? 'border-purple-600 bg-purple-50'
                      : 'border-gray-200 hover:border-purple-300'
                  }`}
                >
                  <div className="text-4xl mb-2">{method.icon}</div>
                  <div className="font-semibold">{method.name}</div>
                </button>
              ))}
            </div>
          </div>

          {/* QR Code */}
          <div className="text-center mb-8">
            <p className="text-xl mb-2">
              {selectedMethod === 'wechat' ? '请使用微信扫码支付' : '请使用支付宝扫码支付'}
            </p>
            <p className="text-sm text-gray-500 mb-6">
              {selectedMethod === 'wechat' ? 'Scan with WeChat to pay' : 'Scan with Alipay to pay'}
            </p>

            <div className="inline-block bg-white p-8 rounded-2xl shadow-lg border-4 border-purple-100">
              <Image
                src={currentMethod?.qr_code_url || ''}
                alt="Payment QR Code"
                width={280}
                height={280}
                className="rounded-lg"
              />
            </div>

            <div className="mt-6 text-sm text-gray-500">
              金额: ¥{order?.amount?.toFixed(2)}
            </div>
          </div>

          {/* Claim payment button */}
          <button
            onClick={handleClaimPayment}
            disabled={claiming}
            className="w-full bg-gradient-to-r from-purple-600 to-blue-600 text-white py-4 rounded-xl text-lg font-semibold hover:from-purple-700 hover:to-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {claiming ? '提交中...' : '我已完成支付，开始生成'}
          </button>

          <p className="text-center text-sm text-gray-500 mt-4">
            点击后管理员将核实您的支付，1-10分钟内确认
          </p>

          {/* Trust badges */}
          <div className="flex justify-center space-x-8 mt-8 text-sm text-gray-500">
            <div className="flex items-center">
              <span className="text-xl mr-2">🔒</span>
              <span>安全支付</span>
            </div>
            <div className="flex items-center">
              <span className="text-xl mr-2">⚡</span>
              <span>快速确认</span>
            </div>
            <div className="flex items-center">
              <span className="text-xl mr-2">💯</span>
              <span>支持退款</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
```

### B. Admin Verification Panel

**File**: `frontend/app/admin/payments/page.tsx`

```typescript
'use client';

import { useState, useEffect } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function AdminPaymentsPage() {
  const [pendingOrders, setPendingOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPendingOrders();

    // Auto-refresh every 10 seconds
    const interval = setInterval(fetchPendingOrders, 10000);
    return () => clearInterval(interval);
  }, []);

  async function fetchPendingOrders() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/orders/pending`, {
        headers: {
          // Add auth token here
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      const data = await response.json();
      setPendingOrders(data.orders || []);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch:', error);
      setLoading(false);
    }
  }

  async function handleVerify(orderId: string, verified: boolean) {
    const notes = verified
      ? '已核实微信/支付宝交易记录'
      : '未找到对应交易记录';

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/admin/orders/${orderId}/verify`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          },
          body: JSON.stringify({ verified, admin_notes: notes })
        }
      );

      if (response.ok) {
        alert(verified ? '支付已确认！' : '支付已拒绝');
        fetchPendingOrders();
      }
    } catch (error) {
      alert('操作失败');
    }
  }

  if (loading) {
    return <div className="p-8">加载中...</div>;
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-6xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">支付确认管理</h1>
          <div className="bg-purple-100 text-purple-800 px-4 py-2 rounded-lg font-semibold">
            待确认: {pendingOrders.length}
          </div>
        </div>

        {pendingOrders.length === 0 ? (
          <div className="bg-white rounded-xl shadow p-12 text-center text-gray-500">
            暂无待确认的支付
          </div>
        ) : (
          <div className="space-y-4">
            {pendingOrders.map((order) => (
              <div key={order.order_id} className="bg-white rounded-xl shadow-md p-6">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                  <div>
                    <p className="text-sm text-gray-500">订单号</p>
                    <p className="font-mono text-sm">{order.order_id}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">用户</p>
                    <p className="font-semibold">{order.user_id.slice(0, 8)}...</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">金额</p>
                    <p className="text-2xl font-bold text-purple-600">¥{order.amount}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">页数</p>
                    <p className="font-semibold">{order.page_count} 页</p>
                  </div>
                </div>

                <div className="mb-6">
                  <p className="text-sm text-gray-500 mb-1">支付方式</p>
                  <p className="font-semibold">
                    {order.payment_method === 'wechat' ? '💚 微信支付' : '💙 支付宝'}
                  </p>
                </div>

                <div className="mb-6">
                  <p className="text-sm text-gray-500 mb-1">用户提交时间</p>
                  <p>{new Date(order.user_claimed_at).toLocaleString('zh-CN')}</p>
                </div>

                {order.user_note && (
                  <div className="mb-6 bg-gray-50 p-4 rounded">
                    <p className="text-sm text-gray-500 mb-1">用户备注</p>
                    <p>{order.user_note}</p>
                  </div>
                )}

                <div className="bg-yellow-50 border border-yellow-200 rounded p-4 mb-6">
                  <p className="font-semibold mb-2">核对步骤：</p>
                  <ol className="text-sm space-y-1 ml-4 list-decimal">
                    <li>打开微信/支付宝，查看收款记录</li>
                    <li>确认收到 ¥{order.amount} 的转账</li>
                    <li>确认转账时间与订单创建时间一致</li>
                    <li>点击下方"确认收款"按钮</li>
                  </ol>
                </div>

                <div className="flex gap-4">
                  <button
                    onClick={() => handleVerify(order.order_id, true)}
                    className="flex-1 bg-green-600 text-white py-3 rounded-lg font-semibold hover:bg-green-700 transition"
                  >
                    ✓ 确认收款
                  </button>
                  <button
                    onClick={() => handleVerify(order.order_id, false)}
                    className="flex-1 bg-red-600 text-white py-3 rounded-lg font-semibold hover:bg-red-700 transition"
                  >
                    ✗ 拒绝
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
```

---

## 5. Setup Instructions

### Step 1: Prepare Your QR Codes

1. Open WeChat → Me → Pay → Receive Money → Save QR Code
2. Open Alipay → Scan → My QR Code → Save
3. Save images as:
   - `frontend/public/qr-codes/wechat-pay.png`
   - `frontend/public/qr-codes/alipay.png`

### Step 2: Create Database Tables

```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend

# Run migrations (create tables)
# You'll need to create migration files or run SQL directly
```

### Step 3: Insert Payment Methods

```sql
INSERT INTO payment_methods (method_type, qr_code_image_url, account_name, is_active, display_order)
VALUES
  ('wechat', '/qr-codes/wechat-pay.png', 'Magic Learning', true, 1),
  ('alipay', '/qr-codes/alipay.png', 'Magic Learning', true, 2);
```

### Step 4: Test the Flow

1. Register new user → See "免费试用" badge
2. Upload 100-page file → Free generation starts
3. Upload 200-page file → Payment page shows
4. Scan QR code, pay ¥29.9
5. Click "我已支付"
6. Admin panel shows pending order
7. Verify payment → Generation starts

---

## 6. Migration to WeChat Pay API Later

When you're ready (after ~100 paying users):

1. Apply for business license
2. Apply for WeChat Merchant account
3. Install `wechatpy` package
4. Update payment flow to use API
5. Remove manual verification

All the database structure supports both methods!

---

**Ready to start building?** Let me know and I'll help you implement step by step!
