import argparse
from getpass import getpass

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.domains.identity.repository import create, get_by_email
from app.models import Role


def create_admin(email: str, full_name: str):
    password = getpass("Initial administrator password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation or len(password) < 12:
        raise SystemExit("Passwords must match and contain at least 12 characters")
    with SessionLocal() as db:
        email = email.lower()
        if get_by_email(db, email):
            raise SystemExit("That email already exists")
        user = create(
            db, email=email, password_hash=hash_password(password), full_name=full_name, role=Role.ADMIN.value
        )
        from app.core.audit import record

        record(db, user.id, "user.bootstrap_created", "user", user.id)
        db.commit()
        print(f"Administrator created with id {user.id}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", required=True)
    sub.add_parser("protect-legacy-files", help="Convertir archivos privados con la API detenida")
    args = parser.parse_args()
    if args.command == "protect-legacy-files":
        from pathlib import Path

        from app.core.config import settings
        from app.storage.private_files import protect_legacy_files

        count = protect_legacy_files(Path(settings.UPLOAD_DIR).resolve())
        print(f"Archivos convertidos: {count}")
    if args.command == "create-admin":
        create_admin(args.email, args.name)
