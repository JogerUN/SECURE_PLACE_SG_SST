"""Shared, bounded authentication budgets. Reserve a slot before expensive password checks."""

import hashlib
import hmac
import time

from fastapi import HTTPException, Request
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import AuthAttempt


def reserve(db: Session, request: Request, email: str) -> str:
    now = int(time.time())
    expiry = now + settings.LOGIN_WINDOW_SECONDS
    db.execute(delete(AuthAttempt).where(AuthAttempt.expires <= now))
    source = request.client.host if request.client else "local"
    sql_insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    for value, limit in (
        ("ip/" + source, settings.LOGIN_SOURCE_LIMIT),
        ("account/" + email.lower(), settings.LOGIN_ACCOUNT_LIMIT),
    ):
        bucket = hmac.new(settings.AUTH_JWT_SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()
        stmt = sql_insert(AuthAttempt).values(bucket=bucket, attempts=1, expires=expiry)
        changed = db.execute(
            stmt.on_conflict_do_update(
                index_elements=[AuthAttempt.bucket],
                set_={"attempts": AuthAttempt.attempts + 1},
                where=AuthAttempt.attempts < limit,
            ).returning(AuthAttempt.bucket)
        ).scalar_one_or_none()
        if changed is None:
            db.commit()
            raise HTTPException(
                429,
                "Demasiados intentos de autenticación",
                headers={"Retry-After": str(settings.LOGIN_WINDOW_SECONDS)},
            )
    db.commit()
    return bucket


def clear_account(db: Session, bucket: str):
    db.execute(delete(AuthAttempt).where(AuthAttempt.bucket == bucket))
