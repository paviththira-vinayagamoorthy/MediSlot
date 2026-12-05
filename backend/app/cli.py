import argparse
from getpass import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.security import hash_password
from app.database import get_session_factory
from app.models.enums import UserRole
from app.models.user import User


def create_admin(email: str, full_name: str) -> int:
    adapter = TypeAdapter(EmailStr)
    try:
        normalized_email = str(adapter.validate_python(email)).casefold()
    except ValidationError:
        print("Provide a valid email address.", file=sys.stderr)
        return 2
    full_name = full_name.strip()
    if not full_name or len(full_name) > 160:
        print("Full name must be between 1 and 160 characters.", file=sys.stderr)
        return 2

    password = getpass("Admin password (minimum 12 characters): ")
    confirmation = getpass("Confirm admin password: ")
    if len(password) < 12 or len(password) > 128:
        print("Password must be between 12 and 128 characters.", file=sys.stderr)
        return 2
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2

    try:
        with get_session_factory()() as session:
            if session.scalar(select(User.id).where(User.email == normalized_email)) is not None:
                print("An account with this email already exists.", file=sys.stderr)
                return 1
            session.add(
                User(
                    full_name=full_name.strip(),
                    email=normalized_email,
                    password_hash=hash_password(password),
                    role=UserRole.ADMIN,
                    is_active=True,
                )
            )
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                print("An account with this email already exists.", file=sys.stderr)
                return 1
    except (SQLAlchemyError, ValueError) as exc:
        print(f"Admin creation failed ({type(exc).__name__}); check database configuration and connectivity.", file=sys.stderr)
        return 1

    print(f"Admin account created for {normalized_email}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MediSlot administrative account tools.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    create_parser = subparsers.add_parser("create-admin", help="Create an admin account securely.")
    create_parser.add_argument("--email", required=True)
    create_parser.add_argument("--full-name", required=True)
    args = parser.parse_args()
    if args.command == "create-admin":
        return create_admin(args.email, args.full_name)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
