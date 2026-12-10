from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import EmployeeProfile, User


def get_by_user_id(db: Session, user_id: int) -> EmployeeProfile | None:
    return db.scalar(
        select(EmployeeProfile)
        .options(joinedload(EmployeeProfile.user))
        .where(EmployeeProfile.user_id == user_id)
    )


def list_profiles(db: Session, query: str | None = None):
    fields = (
        select(
            EmployeeProfile.user_id.label("id_empleado"),
            EmployeeProfile.nombres,
            EmployeeProfile.apellidos,
            User.email.label("correo"),
            User.role.label("rol"),
            EmployeeProfile.cedula,
            EmployeeProfile.cargo,
        )
        .join(User)
        .where(User.is_active.is_(True))
        .order_by(EmployeeProfile.apellidos, EmployeeProfile.nombres)
    )
    rows = db.execute(fields.execution_options(yield_per=200)).mappings()
    if not query:
        return list(rows)
    term = query.casefold()
    return [
        row
        for row in rows
        if any(
            term in (value or "").casefold()
            for value in (row.cedula, row.nombres, row.apellidos, row.cargo, f"{row.nombres} {row.apellidos}")
        )
    ]


def add(db: Session, **values) -> EmployeeProfile:
    profile = EmployeeProfile(**values)
    db.add(profile)
    db.flush()
    return profile
