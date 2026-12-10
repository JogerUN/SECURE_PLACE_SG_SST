from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.domains.employees import repository as employee_repository
from app.domains.employees.pdf import build_employee_pdf
from app.domains.employees.photos import (
    remove_profile_photo,
    resolve_profile_photo,
    store_profile_photo,
)
from app.domains.employees.profiles import (
    create_profile,
    profile_response_data,
    update_profile,
)
from app.domains.employees.schemas import (
    EmployeeProfileCreate,
    EmployeeProfileResponse,
    EmployeeProfileSummaryResponse,
    EmployeeProfileUpdate,
)
from app.models import EmployeeProfile, Role, User
from app.storage.private_files import read_private

router = APIRouter(prefix="/employees", tags=["Employee profiles"])


def _audit_profile(
    db: Session, actor: User, profile: EmployeeProfile, action: str, fields: list[str]
) -> None:
    # Audit only changed field names; never copy medical, demographic, or contract values.
    record(db, actor.id, action, "employee_profile", profile.user_id, ",".join(sorted(fields)))


def _owned_or_admin(user_id: int, actor: User) -> None:
    if actor.role not in {Role.EMPLOYEE.value, Role.ADMIN.value}:
        raise HTTPException(403, "Insufficient permissions")
    if actor.role != Role.ADMIN.value and actor.id != user_id:
        raise HTTPException(404, "Employee profile not found")


def _profile_pdf_response(db: Session, profile: EmployeeProfile):
    pdf = build_employee_pdf(profile_response_data(db, profile))
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="ficha-empleado-{profile.user_id}.pdf"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/me", response_model=EmployeeProfileResponse)
def get_my_profile(
    db: Session = Depends(get_db), user: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN))
):
    profile = employee_repository.get_by_user_id(db, user.id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    return profile_response_data(db, profile)


@router.patch("/me", response_model=EmployeeProfileResponse)
def update_my_profile(
    data: EmployeeProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN)),
):
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "At least one field is required")
    if set(changes) != {"datos_salud"}:
        raise HTTPException(403, "Employees may only update relevant allergies")
    if changes["datos_salud"] is None or set(changes["datos_salud"]) != {"alergias_relevantes"}:
        raise HTTPException(422, "Only relevant allergies may be updated")
    profile = employee_repository.get_by_user_id(db, user.id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    allergies = changes["datos_salud"]["alergias_relevantes"]
    profile.datos_salud = {**(profile.datos_salud or {}), "alergias_relevantes": allergies}
    _audit_profile(
        db, user, profile, "employee_profile.allergies_updated", ["datos_salud.alergias_relevantes"]
    )
    db.commit()
    db.refresh(profile)
    return profile_response_data(db, profile)


@router.get("", response_model=list[EmployeeProfileSummaryResponse])
def list_employees(
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
):
    return employee_repository.list_profiles(db, q.strip() if q and q.strip() else None)


@router.post("", response_model=EmployeeProfileResponse, status_code=201)
def create_employee_profile(
    data: EmployeeProfileCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    user = db.get(User, data.user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    if employee_repository.get_by_user_id(db, user.id) is not None:
        raise HTTPException(409, "Employee profile already exists")
    profile = create_profile(db, user, data.model_dump(exclude={"user_id"}, mode="json"))
    _audit_profile(db, actor, profile, "employee_profile.created", ["profile"])
    db.commit()
    return profile_response_data(db, employee_repository.get_by_user_id(db, user.id))


@router.get("/{employee_id}", response_model=EmployeeProfileResponse)
def get_employee_profile(
    employee_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    record(db, actor.id, "employee_profile.viewed", "employee_profile", profile.user_id)
    db.commit()
    return profile_response_data(db, profile)


@router.patch("/{employee_id}", response_model=EmployeeProfileResponse)
def update_employee_profile(
    employee_id: int,
    data: EmployeeProfileUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    changes = data.model_dump(exclude_unset=True, mode="json")
    if not changes:
        raise HTTPException(422, "At least one field is required")
    if any(changes.get(key) is None for key in ("nombres", "apellidos", "cedula", "cargo") if key in changes):
        raise HTTPException(422, "Names, cédula, and cargo cannot be null")
    update_profile(profile, changes)
    _audit_profile(db, actor, profile, "employee_profile.updated", list(changes))
    db.commit()
    return profile_response_data(db, employee_repository.get_by_user_id(db, employee_id))


@router.put("/me/photo")
async def upload_my_photo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN)),
):
    return await _replace_photo(actor.id, file, db, actor)


@router.put("/{employee_id}/photo")
async def upload_employee_photo(
    employee_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    return await _replace_photo(employee_id, file, db, actor)


@router.get("/me/photo")
def get_my_photo(
    db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN))
):
    return get_employee_photo(actor.id, db, actor)


@router.get("/{employee_id}/photo")
def get_employee_photo(employee_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    _owned_or_admin(employee_id, actor)
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None or not profile.photo_key:
        raise HTTPException(404, "Profile photo not found")
    target = resolve_profile_photo(profile.photo_key)
    if target is None:
        raise HTTPException(404, "Profile photo not found")
    media_type = "image/png" if target.suffix == ".png" else "image/jpeg"
    return Response(
        read_private(target),
        media_type=media_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.delete("/me/photo", status_code=204)
def delete_my_photo(
    db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN))
):
    return _remove_photo(actor.id, db, actor)


@router.delete("/{employee_id}/photo", status_code=204)
def delete_employee_photo(
    employee_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    return _remove_photo(employee_id, db, actor)


@router.get("/me/pdf")
def export_my_profile_pdf(
    db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.EMPLOYEE, Role.ADMIN))
):
    return export_employee_profile_pdf(actor.id, db, actor)


@router.get("/{employee_id}/pdf")
def export_employee_profile_pdf(
    employee_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)
):
    _owned_or_admin(employee_id, actor)
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    _audit_profile(db, actor, profile, "employee_profile.pdf_exported", ["profile_pdf"])
    db.commit()
    return _profile_pdf_response(db, profile)


async def _replace_photo(employee_id: int, file: UploadFile, db: Session, actor: User):
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None:
        raise HTTPException(404, "Employee profile not found")
    new_key, old_key = await store_profile_photo(profile, file)
    profile.photo_key = new_key
    _audit_profile(db, actor, profile, "employee_profile.photo_updated", ["photo_key"])
    try:
        db.commit()
    except Exception:
        db.rollback()
        remove_profile_photo(new_key)
        raise
    remove_profile_photo(old_key)
    return {"foto_disponible": True}


def _remove_photo(employee_id: int, db: Session, actor: User):
    profile = employee_repository.get_by_user_id(db, employee_id)
    if profile is None or not profile.photo_key:
        raise HTTPException(404, "Profile photo not found")
    key = profile.photo_key
    profile.photo_key = None
    _audit_profile(db, actor, profile, "employee_profile.photo_removed", ["photo_key"])
    db.commit()
    remove_profile_photo(key)
