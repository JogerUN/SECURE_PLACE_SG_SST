from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.core.security import hash_password
from app.domains.identity.repository import create, get_by_email
from app.domains.identity.schemas import (
    AuditEventResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.models import AuditEvent, Role, User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def profile(user: User = Depends(current_user)):
    return user


@router.get("", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    return db.scalars(select(User).order_by(User.full_name)).all()


@router.post("", response_model=UserResponse, status_code=201)
def create_user(
    data: UserCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    if data.role not in {role.value for role in Role}:
        raise HTTPException(422, "Role is not supported")
    email = data.email.lower()
    if get_by_email(db, email):
        raise HTTPException(409, "Email already registered")
    try:
        user = create(
            db,
            email=email,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            role=data.role,
        )
    except IntegrityError:
        db.rollback()
        if get_by_email(db, email):
            raise HTTPException(409, "Email already registered") from None
        raise
    record(db, actor.id, "user.created", "user", user.id)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}/deactivate", response_model=UserResponse)
def deactivate_user(
    user_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    user = db.get(User, user_id, with_for_update=True, populate_existing=True)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == actor.id:
        raise HTTPException(400, "Administrators cannot deactivate their own account")
    user.is_active = False
    user.session_version += 1
    record(db, actor.id, "user.deactivated", "user", user.id)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    user = db.get(User, user_id, with_for_update=True, populate_existing=True)
    if not user:
        raise HTTPException(404, "User not found")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "At least one field is required")
    if any(value is None for value in changes.values()):
        raise HTTPException(422, "Fields cannot be null")
    if "role" in changes and changes["role"] not in {role.value for role in Role}:
        raise HTTPException(422, "Role is not supported")
    if user.id == actor.id and (
        changes.get("is_active") is False or changes.get("role", user.role) != Role.ADMIN.value
    ):
        raise HTTPException(400, "Administrators cannot deactivate or demote their own account")
    if any(field in changes and changes[field] != getattr(user, field) for field in ("role", "is_active")):
        user.session_version += 1
    for field, value in changes.items():
        setattr(user, field, value)
    record(db, actor.id, "user.updated", "user", user.id, ",".join(sorted(changes)))
    db.commit()
    db.refresh(user)
    return user


@router.get("/audit-events", response_model=list[AuditEventResponse])
def list_audit_events(
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
):
    return db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)).all()
