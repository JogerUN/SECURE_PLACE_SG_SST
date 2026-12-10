from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.domains.identity import repository as user_repository

DUMMY_HASH = hash_password("unavailable-account-timing-only")


def authenticate(db: Session, email: str, password: str):
    user = user_repository.get_by_email(db, email)

    valid = verify_password(password, user.password_hash if user else DUMMY_HASH)
    if not valid or not user or not user.is_active:
        return None

    token, jti, expires = create_access_token(str(user.id), user.role, user.session_version)
    return {
        "access_token": token,
        "token_type": "bearer",
    }
