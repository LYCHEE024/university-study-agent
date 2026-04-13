"""
Order creation and management service
Updated: Free trial = 50 pages, Admin gets unlimited free
"""
from sqlalchemy.orm import Session
from decimal import Decimal
from datetime import datetime, timedelta
import uuid

from app.db.models import Order, UserFreeTrial, PaymentMethod
from app.models.user import User


class OrderService:

    # Pricing: 100 pages = 39.9 RMB
    PRICE_PER_100_PAGES = Decimal('39.90')
    PAGES_PER_PURCHASE = 100

    def calculate_price(self, page_count: int) -> Decimal:
        """Calculate price based on page count - 39.9 RMB per 100 pages"""
        # Round up to nearest 100 pages
        packages = (page_count + self.PAGES_PER_PURCHASE - 1) // self.PAGES_PER_PURCHASE
        return self.PRICE_PER_100_PAGES * packages

    def check_free_trial_eligibility(self, user: User, db: Session) -> dict:
        """
        Check if user is eligible for free trial or admin free access

        Returns:
        {
            "eligible": True/False,
            "reason": "explanation",
            "max_pages": 50,
            "is_admin": True/False
        }
        """
        # Check if admin first
        if user.is_admin:
            return {
                "eligible": True,
                "is_admin": True,
                "reason": "管理员账户，无限免费生成",
                "max_pages": 999999  # Unlimited
            }

        # Check regular free trial
        free_trial = db.query(UserFreeTrial).filter(
            UserFreeTrial.user_id == user.id
        ).first()

        if not free_trial:
            # New user - eligible!
            return {
                "eligible": True,
                "is_admin": False,
                "reason": "新用户首次免费生成（最多50页）",
                "max_pages": 50
            }

        if free_trial.trial_used:
            return {
                "eligible": False,
                "is_admin": False,
                "reason": "您已使用过免费试用",
                "max_pages": 0
            }

        return {
            "eligible": True,
            "is_admin": False,
            "reason": "首次免费生成（最多50页）",
            "max_pages": 50
        }

    def create_free_trial_order(
        self,
        user: User,
        upload_id: str,
        page_count: int,
        db: Session
    ) -> Order:
        """
        Create free trial order (50 pages max for regular users)
        """
        # Check if admin
        is_admin = user.is_admin

        # Limit to 50 pages for regular users, unlimited for admin
        if is_admin:
            actual_pages = page_count  # Admin gets full file for free
            order_id = f"ADMIN-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
            payment_method = 'admin_free'
            is_admin_free = True
            is_free_trial = False
        else:
            actual_pages = min(page_count, 50)
            order_id = f"FREE-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
            payment_method = 'free_trial'
            is_admin_free = False
            is_free_trial = True

        # Create order
        order = Order(
            order_id=order_id,
            user_id=user.id,
            upload_id=upload_id,
            amount=Decimal('0.00'),
            page_count=actual_pages,
            is_free_trial=is_free_trial,
            is_admin_free=is_admin_free,
            payment_method=payment_method,
            payment_status='verified',  # Auto-verified for free/admin
            verified_by_admin=True,
            verified_at=datetime.now(),
            generation_started=False
        )
        db.add(order)

        # Mark trial as used (only for non-admin users)
        if not is_admin:
            free_trial = db.query(UserFreeTrial).filter(
                UserFreeTrial.user_id == user.id
            ).first()

            if not free_trial:
                free_trial = UserFreeTrial(user_id=user.id)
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
        user: User,
        upload_id: str,
        page_count: int,
        payment_method: str,
        db: Session
    ) -> Order:
        """
        Create paid order (for users who exhausted free trial)
        """
        # Admin never needs to pay
        if user.is_admin:
            return self.create_free_trial_order(user, upload_id, page_count, db)

        amount = self.calculate_price(page_count)
        order_id = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

        order = Order(
            order_id=order_id,
            user_id=user.id,
            upload_id=upload_id,
            amount=amount,
            page_count=page_count,
            is_free_trial=False,
            is_admin_free=False,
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
            raise ValueError(f"Order is not in pending state (current: {order.payment_status})")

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
            # from app.services.generation_trigger import start_generation
            # start_generation(order.upload_id, order.order_id)
        else:
            order.payment_status = 'failed'
            order.admin_notes = admin_notes

        db.commit()
        db.refresh(order)

        return order

    def get_pending_orders(self, db: Session):
        """
        Get all orders waiting for admin verification
        """
        orders = db.query(Order).filter(
            Order.payment_status == 'user_claimed_paid'
        ).order_by(Order.user_claimed_paid_at.desc()).all()

        return orders

    def get_user_order_history(self, user_id: str, db: Session):
        """
        Get user's order history
        """
        orders = db.query(Order).filter(
            Order.user_id == user_id
        ).order_by(Order.created_at.desc()).all()

        return orders
