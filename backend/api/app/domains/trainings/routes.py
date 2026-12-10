from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.core.timestamps import as_utc
from app.domains.notifications.inbox import upcoming_for
from app.domains.trainings.schemas import (
    AttendanceCreate,
    TrainingAttendanceUpdate,
    TrainingAttendeeResponse,
    TrainingCreate,
    TrainingReminderResponse,
    TrainingResponse,
    TrainingUpdate,
)
from app.events.confirmations import confirm
from app.events.schemas import ConfirmationInput
from app.models import Role, Training, TrainingAttendance, User

router = APIRouter(prefix="/capacitaciones", tags=["Trainings"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _validate_participants(db: Session, participant_ids: list[int]) -> list[int]:
    if len(set(participant_ids)) != len(participant_ids):
        raise HTTPException(422, "participant_ids must not contain duplicates")
    if not participant_ids:
        return []
    users = db.scalars(
        select(User).where(
            User.id.in_(participant_ids), User.is_active.is_(True), User.role == Role.EMPLOYEE.value
        )
    ).all()
    if {user.id for user in users} != set(participant_ids):
        raise HTTPException(422, "All participants must be active employee accounts")
    return participant_ids


@router.post("", response_model=TrainingResponse, status_code=201)
def create_training(
    data: TrainingCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    if as_utc(data.ends_at) <= as_utc(data.starts_at):
        raise HTTPException(422, "Training end must be after start")
    participant_ids = _validate_participants(db, data.participant_ids)
    training = Training(**data.model_dump(exclude={"participant_ids"}), created_by=actor.id)
    db.add(training)
    db.flush()
    db.add_all(
        TrainingAttendance(training_id=training.id, employee_id=user_id) for user_id in participant_ids
    )
    record(db, actor.id, "training.created", "training", training.id)
    db.commit()
    db.refresh(training)
    return training


def visible_trainings(actor):
    query = select(Training)
    if actor.role != Role.ADMIN:
        query = query.join(TrainingAttendance).where(TrainingAttendance.employee_id == actor.id)
    return query


@router.get("", response_model=list[TrainingResponse])
def list_trainings(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    return db.scalars(visible_trainings(actor).order_by(Training.starts_at.desc())).all()


@router.get("/notificaciones", response_model=list[TrainingReminderResponse])
def list_training_reminders(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    """Live in-app reminders for future scheduled trainings the user is enrolled in."""
    return (
        db.execute(
            select(
                Training.id.label("training_id"),
                Training.title,
                Training.topic,
                Training.starts_at,
                Training.instructor,
            )
            .join(TrainingAttendance, TrainingAttendance.training_id == Training.id)
            .where(*upcoming_for(actor.id, _now()))
            .order_by(Training.starts_at)
        )
        .mappings()
        .all()
    )


@router.get("/{training_id}", response_model=TrainingResponse)
def get_training(training_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    training = db.scalar(visible_trainings(actor).where(Training.id == training_id))
    if training is None:
        raise HTTPException(404, "Training not found")
    return training


@router.patch("/{training_id}", response_model=TrainingResponse)
def update_training(
    training_id: int,
    data: TrainingUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    training = db.get(Training, training_id, with_for_update=True)
    if training is None:
        raise HTTPException(404, "Training not found")
    if training.status != "scheduled":
        raise HTTPException(409, "Only scheduled trainings can be edited")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "At least one field is required")
    if any(value is None for value in changes.values()):
        raise HTTPException(422, "Training fields cannot be null")
    starts_at = changes.get("starts_at", training.starts_at)
    ends_at = changes.get("ends_at", training.ends_at)
    if as_utc(ends_at) <= as_utc(starts_at):
        raise HTTPException(422, "Training end must be after start")
    participant_ids = changes.pop("participant_ids", None)
    if participant_ids is not None:
        participant_ids = _validate_participants(db, participant_ids)
        has_records = db.scalar(
            select(func.count())
            .select_from(TrainingAttendance)
            .where(TrainingAttendance.training_id == training_id, TrainingAttendance.attended.is_not(None))
        )
        if training.attendance_open or has_records:
            raise HTTPException(409, "Participants cannot change after attendance registration starts")
        existing = db.scalars(
            select(TrainingAttendance).where(TrainingAttendance.training_id == training_id)
        ).all()
        by_employee = {row.employee_id: row for row in existing}
        for employee_id in participant_ids:
            if employee_id not in by_employee:
                db.add(TrainingAttendance(training_id=training_id, employee_id=employee_id))
        for row in existing:
            if row.employee_id not in participant_ids:
                db.delete(row)
    if as_utc(starts_at) != as_utc(training.starts_at):
        db.execute(
            update(TrainingAttendance)
            .where(TrainingAttendance.training_id == training_id)
            .values(reminder_read_at=None, notified_at=_now())
        )
    for field, value in changes.items():
        setattr(training, field, value)
    record(db, actor.id, "training.updated", "training", training.id, ",".join(sorted(data.model_fields_set)))
    db.commit()
    db.refresh(training)
    return training


@router.patch("/{training_id}/cancel", response_model=TrainingResponse)
def cancel_training(
    training_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    training = db.get(Training, training_id)
    if not training:
        raise HTTPException(404, "Training not found")
    if training.status != "scheduled":
        raise HTTPException(409, "Only scheduled trainings can be cancelled")
    training.status = "cancelled"
    record(db, actor.id, "training.cancelled", "training", training.id)
    db.commit()
    db.refresh(training)
    return training


@router.post("/{training_id}/asistencia/activar", response_model=TrainingResponse)
def activate_attendance(
    training_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    training = db.get(Training, training_id)
    if not training:
        raise HTTPException(404, "Training not found")
    if training.status != "scheduled":
        raise HTTPException(409, "Cancelled trainings cannot open attendance")
    if as_utc(_now()) < as_utc(training.ends_at):
        raise HTTPException(409, "Attendance opens after the training ends")
    if training.attendance_open:
        raise HTTPException(409, "Attendance is already open")
    training.attendance_open = True
    record(db, actor.id, "training.attendance_opened", "training", training.id)
    db.commit()
    db.refresh(training)
    return training


@router.get("/{training_id}/asistencia", response_model=list[TrainingAttendeeResponse])
def list_attendance(
    training_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
):
    if db.get(Training, training_id) is None:
        raise HTTPException(404, "Training not found")
    rows = db.execute(
        select(TrainingAttendance, User.full_name)
        .join(User, User.id == TrainingAttendance.employee_id)
        .where(TrainingAttendance.training_id == training_id)
        .order_by(User.full_name, User.id)
    ).all()
    return [
        TrainingAttendeeResponse(
            employee_id=row.employee_id,
            full_name=full_name,
            attended=row.attended,
            recorded_at=row.recorded_at,
        )
        for row, full_name in rows
    ]


@router.get("/{training_id}/asistencia/me", response_model=TrainingAttendeeResponse)
def get_my_attendance(training_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    row = db.scalar(
        select(TrainingAttendance).where(
            TrainingAttendance.training_id == training_id, TrainingAttendance.employee_id == actor.id
        )
    )
    if row is None:
        raise HTTPException(404, "Attendance registration not found")
    return TrainingAttendeeResponse(
        employee_id=actor.id, full_name=actor.full_name, attended=row.attended, recorded_at=row.recorded_at
    )


@router.post("/{training_id}/asistencia", status_code=204)
def record_attendance(
    training_id: int,
    data: AttendanceCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    training = db.get(Training, training_id)
    if not training or training.status != "scheduled":
        raise HTTPException(404, "Training not found or closed")
    if not training.attendance_open or as_utc(_now()) < as_utc(training.ends_at):
        raise HTTPException(409, "Attendance is available after the training ends and registration is opened")
    attendance = db.scalar(
        select(TrainingAttendance).where(
            TrainingAttendance.training_id == training_id, TrainingAttendance.employee_id == actor.id
        )
    )
    if attendance is None:
        raise HTTPException(404, "User is not a participant in this training")
    attendance.attended = data.attended
    attendance.recorded_at = _now()
    record(db, actor.id, "training.attendance_recorded", "training", training_id)
    db.commit()


@router.put("/{training_id}/asistencia/{employee_id}", response_model=TrainingAttendeeResponse)
def update_attendance(
    training_id: int,
    employee_id: int,
    data: TrainingAttendanceUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    training = db.get(Training, training_id)
    if training is None:
        raise HTTPException(404, "Training not found")
    if not training.attendance_open:
        raise HTTPException(409, "Attendance registration is not open")
    attendance = db.scalar(
        select(TrainingAttendance).where(
            TrainingAttendance.training_id == training_id, TrainingAttendance.employee_id == employee_id
        )
    )
    if attendance is None:
        raise HTTPException(404, "User is not a participant in this training")
    attendance.attended = data.attended
    attendance.recorded_at = _now()
    record(db, actor.id, "training.attendance_updated", "training", training_id, str(employee_id))
    db.commit()
    db.refresh(attendance)
    return TrainingAttendeeResponse(
        employee_id=employee_id,
        full_name=db.get(User, employee_id).full_name,
        attended=attendance.attended,
        recorded_at=attendance.recorded_at,
    )


@router.put("/{training_id}/confirmacion")
def confirm_event(
    training_id: int,
    data: ConfirmationInput,
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    return confirm(db, actor, Training, training_id, data)


@router.get("/{training_id}/confirmaciones")
def confirmations(
    training_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    if db.get(Training, training_id) is None:
        raise HTTPException(404, "Evento no encontrado")
    rows = db.scalars(
        select(TrainingAttendance.confirmation)
        .where(TrainingAttendance.training_id == training_id, TrainingAttendance.confirmation.is_not(None))
        .order_by(TrainingAttendance.id)
    )
    return list(rows)
