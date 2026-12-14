"""
Add is_admin column to existing users table
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.base import SessionLocal, engine
from sqlalchemy import text

def add_admin_columns():
    print("Adding admin columns to users table...")

    db = SessionLocal()
    try:
        # Add is_admin column
        db.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS is_admin BOOLEAN DEFAULT FALSE;
        """))

        # Add admin_notes column
        db.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS admin_notes TEXT;
        """))

        db.commit()
        print("✓ Admin columns added successfully")

        # Make lyzgyh97@icloud.com an admin
        result = db.execute(text("""
            UPDATE users
            SET is_admin = TRUE, admin_notes = 'Founder - unlimited free access'
            WHERE email = 'lyzgyh97@icloud.com'
            RETURNING email, username, is_admin;
        """))

        user = result.fetchone()
        if user:
            print(f"✓ User {user[0]} is now an admin")
            print(f"  Username: {user[1]}")
            print(f"  Admin: {user[2]}")
        else:
            print("✗ User lyzgyh97@icloud.com not found")

        db.commit()

    except Exception as e:
        print(f"✗ Error: {e}")
        db.rollback()
        return False
    finally:
        db.close()

    return True

if __name__ == "__main__":
    success = add_admin_columns()
    sys.exit(0 if success else 1)
