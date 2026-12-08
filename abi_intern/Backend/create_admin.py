"""CLI helper to create or promote a POWER HOUSE Admin user interactively."""

import getpass
import sys

from auth import hash_password
from database import Base, SessionLocal, engine
from models import User


def main() -> int:
    Base.metadata.create_all(bind=engine)
    print("=== POWER HOUSE Admin Bootstrap ===")
    email = input("Admin Email: ").strip().lower()
    if not email or "@" not in email:
        print("Error: Valid email is required.")
        return 1
    full_name = input("Full Name [POWER HOUSE Admin]: ").strip() or "POWER HOUSE Admin"
    password = getpass.getpass("Admin Password (min 6 chars): ")
    if len(password) < 6:
        print("Error: Password must be at least 6 characters.")
        return 1

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.role = "admin"
            user.hashed_password = hash_password(password)
            user.full_name = full_name
            user.is_active = True
            db.commit()
            print(f"Updated existing user '{email}' to admin.")
        else:
            user = User(
                full_name=full_name,
                email=email,
                hashed_password=hash_password(password),
                role="admin",
                is_active=True,
            )
            db.add(user)
            db.commit()
            print(f"Created admin user '{email}'.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
