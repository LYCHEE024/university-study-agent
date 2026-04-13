"""
User model for authentication and user management.
"""
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db.base import Base


# Constants for payment system
FREE_TRIAL_PAGES = 30  # Free pages for new users
PAGES_PER_PURCHASE = 100  # Pages per purchase
PRICE_PER_PURCHASE = 39.9  # RMB per 100 pages


class SubscriptionTier(str, enum.Enum):
    """Subscription tier enum"""
    FREE = "free"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class User(Base):
    """User model for authentication"""
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)  # UUID as string
    email = Column(String, unique=True, nullable=True, index=True)
    phone = Column(String, unique=True, nullable=True, index=True)
    wechat_openid = Column(String, unique=True, nullable=True, index=True)
    password_hash = Column(String, nullable=True)  # Nullable for OAuth-only users
    username = Column(String, unique=True, nullable=False, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Password reset fields
    reset_token = Column(String, nullable=True, index=True)
    reset_token_expires = Column(DateTime, nullable=True)
    subscription_tier = Column(
        SQLEnum(SubscriptionTier),
        default=SubscriptionTier.FREE,
        nullable=False
    )

    # Page balance system (payment)
    page_balance = Column(Integer, default=FREE_TRIAL_PAGES, nullable=False)  # 30 free pages for new users
    total_pages_used = Column(Integer, default=0, nullable=False)  # Total pages ever used
    total_pages_purchased = Column(Integer, default=0, nullable=False)  # Total pages purchased

    # Admin privileges
    is_admin = Column(Boolean, default=False, nullable=False)
    admin_notes = Column(String, nullable=True)  # Notes about admin privileges

    def __repr__(self):
        return f"<User {self.username} ({self.email or self.wechat_openid})>"

    def has_enough_pages(self, pages_needed: int) -> bool:
        """Check if user has enough pages"""
        return self.page_balance >= pages_needed

    def deduct_pages(self, pages: int) -> bool:
        """Deduct pages from balance. Returns True if successful."""
        if self.page_balance >= pages:
            self.page_balance -= pages
            self.total_pages_used += pages
            return True
        return False

    def add_pages(self, pages: int) -> None:
        """Add pages to balance (after payment)"""
        self.page_balance += pages
        self.total_pages_purchased += pages
