"""
Run database migration for payment system
This will create the new tables and make lyzgyh97@icloud.com an admin
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.base import SessionLocal, engine
from app.db.models import (
    Order, UserFreeTrial, PaymentMethod, PaymentTransaction
)
from app.models.user import User
from sqlalchemy import text

def run_migration():
    print("Starting payment system migration...")
    print("=" * 60)

    # Create all tables
    print("\n1. Creating database tables...")
    try:
        # Import Base to ensure all models are registered
        from app.db.base import Base
        Base.metadata.create_all(bind=engine)
        print("✓ Tables created successfully")
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        return False

    # Make lyzgyh97@icloud.com an admin
    print("\n2. Setting up admin account...")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == 'lyzgyh97@icloud.com').first()

        if user:
            user.is_admin = True
            user.admin_notes = 'Founder - unlimited free access'
            db.commit()
            print(f"✓ User {user.email} is now an admin")
            print(f"  Username: {user.username}")
            print(f"  Admin: {user.is_admin}")
        else:
            print("✗ User lyzgyh97@icloud.com not found!")
            print("  Please register this email first, then run migration again")

    except Exception as e:
        print(f"✗ Error setting admin: {e}")
        db.rollback()
        return False
    finally:
        db.close()

    # Insert payment methods
    print("\n3. Adding payment methods...")
    db = SessionLocal()
    try:
        # Check if payment methods already exist
        existing = db.query(PaymentMethod).count()

        if existing == 0:
            wechat = PaymentMethod(
                method_type='wechat',
                qr_code_image_url='/qr-codes/wechat-pay.png',
                account_name='Magic Learning',
                is_active=True,
                display_order=1
            )
            alipay = PaymentMethod(
                method_type='alipay',
                qr_code_image_url='/qr-codes/alipay.png',
                account_name='Magic Learning',
                is_active=True,
                display_order=2
            )
            db.add(wechat)
            db.add(alipay)
            db.commit()
            print("✓ Payment methods added (WeChat, Alipay)")
        else:
            print(f"✓ Payment methods already exist ({existing} found)")

    except Exception as e:
        print(f"✗ Error adding payment methods: {e}")
        db.rollback()
        return False
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("✓ Migration completed successfully!")
    print("\nNext steps:")
    print("1. Add your QR code images to frontend/public/qr-codes/")
    print("2. Test the payment system by uploading a file")
    print("3. As admin (lyzgyh97@icloud.com), you get unlimited free generations")
    print("\nFree trial rules:")
    print("- New users: First 50 pages FREE")
    print("- Admin (you): Unlimited FREE")
    print("- Regular pricing: ¥29.9 for 200 pages")
    print("=" * 60)

    return True


if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
