"""
Order API endpoints - Page Balance System
Manual Alipay QR code payment verification with order codes
"""
import random
import string
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from decimal import Decimal

from app.db.base import get_db
from app.db.models import Order
from app.auth.dependencies import get_current_user
from app.models.user import User, FREE_TRIAL_PAGES, PAGES_PER_PURCHASE, PRICE_PER_PURCHASE

router = APIRouter()


def _generate_order_code(db: Session) -> str:
    """Generate a unique 4-char alphanumeric code (uppercase, no ambiguous chars)"""
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # No I/O/0/1 to avoid confusion
    for _ in range(20):
        code = "".join(random.choices(chars, k=4))
        existing = db.query(Order).filter(
            Order.order_code == code,
            Order.payment_status.in_(["pending", "user_claimed_paid"]),
        ).first()
        if not existing:
            return code
    return "".join(random.choices(chars, k=6))  # Fallback to 6 chars


# ============ PAGE BALANCE ENDPOINTS ============

class PageBalanceResponse(BaseModel):
    page_balance: int
    total_pages_used: int
    total_pages_purchased: int
    free_trial_pages: int = FREE_TRIAL_PAGES
    price_per_100_pages: float = PRICE_PER_PURCHASE


class AddPagesRequest(BaseModel):
    user_email: str
    pages: int = PAGES_PER_PURCHASE  # Default 100 pages
    admin_notes: str = ""


class CreateOrderRequest(BaseModel):
    pages: int = PAGES_PER_PURCHASE


class ClaimPaymentRequest(BaseModel):
    transaction_note: str = ""


@router.get("/balance", response_model=PageBalanceResponse)
async def get_page_balance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's current page balance"""
    return PageBalanceResponse(
        page_balance=current_user.page_balance,
        total_pages_used=current_user.total_pages_used,
        total_pages_purchased=current_user.total_pages_purchased
    )


# ============ ORDER CODE PAYMENT FLOW ============

@router.post("/orders/create")
async def create_order(
    request: CreateOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a pending order with a short order code for Alipay payment matching"""
    pages = request.pages
    packages = (pages + PAGES_PER_PURCHASE - 1) // PAGES_PER_PURCHASE
    amount = round(PRICE_PER_PURCHASE * packages, 2)

    order_code = _generate_order_code(db)
    order_id = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}-{order_code}"

    order = Order(
        order_id=order_id,
        order_code=order_code,
        user_id=current_user.id,
        upload_id=None,
        amount=Decimal(str(amount)),
        page_count=packages * PAGES_PER_PURCHASE,
        is_free_trial=False,
        is_admin_free=False,
        payment_method="alipay",
        payment_status="pending",
        generation_started=False,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.order_id,
        "order_code": order.order_code,
        "amount": float(order.amount),
        "pages": order.page_count,
        "status": order.payment_status,
    }


@router.post("/orders/{order_id}/claim")
async def claim_payment(
    order_id: str,
    request: ClaimPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """User claims they have paid for the order"""
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your order")
    if order.payment_status != "pending":
        raise HTTPException(status_code=400, detail=f"Order is not pending (current: {order.payment_status})")

    order.payment_status = "user_claimed_paid"
    order.user_claimed_paid_at = datetime.now()
    order.user_transaction_note = request.transaction_note
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.order_id,
        "status": order.payment_status,
        "message": "Payment claim received. Waiting for admin verification.",
    }


@router.get("/orders/status/{order_id}")
async def get_order_status(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Poll order status (used by frontend to detect when admin verifies)"""
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your order")

    return {
        "order_id": order.order_id,
        "status": order.payment_status,
        "pages": order.page_count,
        "page_balance": current_user.page_balance,
    }


# ============ ADMIN ENDPOINTS ============

@router.get("/admin/orders/pending")
async def admin_get_pending_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all orders claimed as paid, waiting for admin verification"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    orders = db.query(Order).filter(
        Order.payment_status == "user_claimed_paid"
    ).order_by(Order.user_claimed_paid_at.desc()).all()

    result = []
    for o in orders:
        user = db.query(User).filter(User.id == o.user_id).first()
        result.append({
            "order_id": o.order_id,
            "order_code": o.order_code,
            "username": user.username if user else "unknown",
            "email": user.email if user else None,
            "amount": float(o.amount),
            "pages": o.page_count,
            "claimed_at": o.user_claimed_paid_at.isoformat() if o.user_claimed_paid_at else None,
            "transaction_note": o.user_transaction_note,
        })

    return {"orders": result}


@router.post("/admin/orders/{order_id}/verify")
async def admin_verify_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Admin verifies payment and credits pages to the user"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.payment_status not in ("pending", "user_claimed_paid"):
        raise HTTPException(status_code=400, detail=f"Order cannot be verified (status: {order.payment_status})")

    # Mark order as verified
    order.payment_status = "verified"
    order.verified_by_admin = True
    order.verified_at = datetime.now()
    order.admin_user_id = current_user.id

    # Credit pages to the user
    user = db.query(User).filter(User.id == order.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Order user not found")

    user.add_pages(order.page_count)
    db.commit()

    return {
        "success": True,
        "order_id": order.order_id,
        "order_code": order.order_code,
        "pages_added": order.page_count,
        "user_email": user.email,
        "username": user.username,
        "new_balance": user.page_balance,
    }


@router.post("/admin/add-pages")
async def admin_add_pages(
    request: AddPagesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Admin adds pages to user after verifying payment (Alipay QR code)"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    user = db.query(User).filter(User.email == request.user_email).first()
    if not user:
        raise HTTPException(status_code=404, detail=f"User not found: {request.user_email}")

    old_balance = user.page_balance
    user.add_pages(request.pages)
    db.commit()

    return {
        "success": True,
        "user_email": user.email,
        "username": user.username,
        "pages_added": request.pages,
        "old_balance": old_balance,
        "new_balance": user.page_balance,
        "admin_notes": request.admin_notes,
        "message": f"Added {request.pages} pages to {user.username}"
    }


@router.get("/admin/users")
async def admin_list_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all users with their page balance (admin only)"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    users = db.query(User).order_by(User.created_at.desc()).all()

    return {
        "total_users": len(users),
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "username": u.username,
                "page_balance": u.page_balance,
                "total_pages_used": u.total_pages_used,
                "total_pages_purchased": u.total_pages_purchased,
                "is_admin": u.is_admin,
                "created_at": u.created_at.isoformat()
            }
            for u in users
        ]
    }
