from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.employees import repository as employee_repository
from app.models import EmployeeProfile, Training, TrainingAttendance, User

PROFILE_GROUPS = {
    "datos_sociodemograficos",
    "datos_salud",
    "contrato_modalidad",
    "arl_info",
    "datos_psicosociales",
}


def profile_values(data: dict) -> dict:
    values = {key: value for key, value in data.items() if key in {"nombres", "apellidos", "cedula", "cargo"}}
    values.update({key: data[key] for key in PROFILE_GROUPS if key in data})
    return values


def create_profile(db: Session, user: User, data: dict) -> EmployeeProfile:
    values = profile_values(data)
    values["user_id"] = user.id
    return employee_repository.add(db, **values)


def update_profile(profile: EmployeeProfile, data: dict) -> None:
    for key, value in profile_values(data).items():
        setattr(profile, key, value)


def profile_response_data(db: Session, profile: EmployeeProfile) -> dict:
    rows = db.execute(
        select(TrainingAttendance, Training)
        .join(Training, Training.id == TrainingAttendance.training_id)
        .where(
            TrainingAttendance.employee_id == profile.user_id,
            TrainingAttendance.attended.is_not(None),
            TrainingAttendance.recorded_at.is_not(None),
        )
        .order_by(Training.starts_at.desc(), Training.id.desc())
    ).all()
    return {
        "id_empleado": profile.user_id,
        "nombres": profile.nombres,
        "apellidos": profile.apellidos,
        "correo": profile.user.email,
        "rol": profile.user.role,
        "cedula": profile.cedula,
        "cargo": profile.cargo,
        "foto_disponible": bool(profile.photo_key),
        "datos_sociodemograficos": profile.datos_sociodemograficos,
        "datos_salud": profile.datos_salud,
        "contrato_modalidad": profile.contrato_modalidad,
        "arl_info": profile.arl_info,
        "datos_psicosociales": profile.datos_psicosociales,
        "capacitaciones_registradas": [
            {
                "id": training.id,
                "title": training.title,
                "topic": training.topic,
                "instructor": training.instructor,
                "starts_at": training.starts_at,
                "ends_at": training.ends_at,
                "status": training.status,
                "attended": attendance.attended,
                "recorded_at": attendance.recorded_at,
            }
            for attendance, training in rows
        ],
    }
