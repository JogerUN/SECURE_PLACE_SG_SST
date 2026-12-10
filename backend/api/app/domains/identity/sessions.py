from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import bearer, current_user
from app.core.security import hash_password, verify_password
from app.domains.identity.authentication import authenticate
from app.domains.identity.login_limits import clear_account, reserve
from app.domains.identity.schemas import TokenResponse
from app.models import RevokedToken, User

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    bucket = reserve(db, request, data.email)
    result = authenticate(db, data.email.lower(), data.password)
    if not result:
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    clear_account(db, bucket)
    db.commit()
    return result


@router.delete("/session", status_code=204)
def logout(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(bearer),
):
    from app.core.security import decode_access_token

    payload = decode_access_token(token.credentials)
    db.add(RevokedToken(jti=payload["jti"], expires_at=datetime.fromtimestamp(payload["exp"], timezone.utc)))
    db.commit()


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


@router.put("/password", status_code=204)
def change_password(
    data: PasswordChange, request: Request, db: Session = Depends(get_db), actor: User = Depends(current_user)
):
    bucket = reserve(db, request, actor.email)
    user = db.get(User, actor.id, with_for_update=True)
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(403, "Reautenticación fallida")
    user.password_hash = hash_password(data.new_password)
    user.session_version += 1
    clear_account(db, bucket)
    record(db, user.id, "user.password_changed", "user", user.id)
    db.commit()
