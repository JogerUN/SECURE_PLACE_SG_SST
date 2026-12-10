from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.timestamps import as_utc
from app.events.schemas import ConfirmationInput
from app.models import (
    EmployeeProfile,
    Meeting,
    MeetingAttendance,
    TrainingAttendance,
    User,
)


def confirm(db: Session, actor: User, event_type, event_id: int, data: ConfirmationInput):
    event = db.get(event_type, event_id, with_for_update=True)
    if event_type is Meeting:
        roster, parent, person = (
            MeetingAttendance,
            MeetingAttendance.meeting_id,
            MeetingAttendance.attendee_id,
        )
    else:
        roster, parent, person = (
            TrainingAttendance,
            TrainingAttendance.training_id,
            TrainingAttendance.employee_id,
        )
    row = db.scalar(select(roster).where(parent == event_id, person == actor.id).with_for_update())
    if event is None or row is None:
        raise HTTPException(404, "Convocatoria no encontrada")
    now = datetime.now(timezone.utc)
    if not event.requires_confirmation or event.status != "scheduled" or as_utc(event.starts_at) <= now:
        raise HTTPException(409, "El evento no admite confirmaciones")
    profile = db.get(EmployeeProfile, actor.id)
    if not profile or not profile.cedula:
        raise HTTPException(409, "Se requiere una ficha de empleado con identificación")
    identity = {"nombres": profile.nombres, "apellidos": profile.apellidos, "cedula": profile.cedula}
    row.confirmation = {**identity, **data.model_dump(), "confirmed_at": now.isoformat()}
    record(db, actor.id, "event.confirmed", event_type.__tablename__, event_id)
    db.commit()
    return row.confirmation
