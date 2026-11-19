from sqlalchemy.exc import IntegrityError

from app.database.session import SessionLocal
from app.models.user import User
from app.core.security import hash_password


def create_admin():
    print("\n=== GigWiser Admin Account Setup ===\n")

    full_name = input("Enter administrator name: ").strip()
    email = input("Enter administrator email: ").strip().lower()
    password = input("Enter administrator password: ")
    confirm_password = input("Confirm administrator password: ")

    if not full_name or not email:
        print("Error: Name and email are required.")
        return

    if len(password) < 8:
        print("Error: Password must contain at least 8 characters.")
        return

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("Error: An account with this email already exists.")
            return

        admin = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role="admin"
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdministrator account created successfully!")
        print(f"Name: {admin.full_name}")
        print(f"Email: {admin.email}")
        print(f"Role: {admin.role}")

    except IntegrityError:
        db.rollback()
        print("Error: An account with this email already exists.")

    except Exception as error:
        db.rollback()
        print(f"Error creating administrator: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()