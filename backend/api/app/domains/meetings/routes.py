from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.core.timestamps import as_utc
from app.domains.meetings.permissions import MANAGERS
from app.domains.meetings.quorum import calculate_quorum
from app.domains.meetings.schemas import (
    MeetingAttendanceUpdate,
    MeetingCreate,
    MeetingDetailResponse,
    MeetingNotificationResponse,
    MeetingQuorumResponse,
    MeetingResponse,
    MeetingUpdate,
)
from app.events.confirmations import confirm
from app.events.schemas import ConfirmationInput
from app.models import (
    Meeting,
    MeetingAttendance,
    MeetingMinutes,
    MeetingNotification,
    OfficialMinutes,
    Role,
    User,
)

router = APIRouter(prefix="/reuniones", tags=["COPASST"])

COMMITTEE_ROLES = (Role.SECRETARY.value, Role.COPASST_MEMBER.value)


def _committee_recipients(db: Session) -> list[User]:
    return db.scalars(
        select(User).where(User.is_active.is_(True), User.role.in_(COMMITTEE_ROLES)).order_by(User.id)
    ).all()


def _notify_recipients(db: Session, meeting: Meeting, recipient_ids: list[int], action: str) -> None:
    label = {
        "created": "Nueva convocatoria",
        "updated": "Convocatoria actualizada",
        "cancelled": "Reunión cancelada",
    }[action]
    message = f"{label}: {meeting.title}; {meeting.starts_at.isoformat()}; {meeting.location}"
    for recipient_id in recipient_ids:
        db.add(
            MeetingNotification(
                recipient_id=recipient_id, meeting_id=meeting.id, title=label, message=message
            )
        )


@router.post("", response_model=MeetingResponse, status_code=201)
def create_meeting(
    data: MeetingCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    if as_utc(data.ends_at) <= as_utc(data.starts_at):
        raise HTTPException(422, "Meeting end must be after start")
    meeting = Meeting(**data.model_dump(), created_by=actor.id)
    db.add(meeting)
    db.flush()
    recipients = _committee_recipients(db)
    for recipient in recipients:
        db.add(MeetingAttendance(meeting_id=meeting.id, attendee_id=recipient.id))
    _notify_recipients(db, meeting, [recipient.id for recipient in recipients], "created")
    record(db, actor.id, "meeting.created", "meeting", meeting.id)
    db.commit()
    db.refresh(meeting)
    return meeting


def visible_meetings(actor: User):
    query = select(Meeting)
    if actor.role not in MANAGERS:
        query = query.join(MeetingAttendance).where(MeetingAttendance.attendee_id == actor.id)
    return query


@router.get("", response_model=list[MeetingResponse])
def list_meetings(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    return db.scalars(visible_meetings(actor).order_by(Meeting.starts_at.desc())).all()


@router.patch("/{meeting_id}/cancel", response_model=MeetingResponse)
def cancel_meeting(
    meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    meeting = db.get(Meeting, meeting_id, with_for_update=True)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    if meeting.status != "scheduled":
        raise HTTPException(409, "Only scheduled meetings can be cancelled")
    meeting.status = "cancelled"
    recipients = db.scalars(
        select(MeetingAttendance.attendee_id).where(MeetingAttendance.meeting_id == meeting.id)
    ).all()
    _notify_recipients(db, meeting, recipients, "cancelled")
    record(db, actor.id, "meeting.cancelled", "meeting", meeting.id)
    db.commit()
    db.refresh(meeting)
    return meeting


@router.patch("/{meeting_id}", response_model=MeetingResponse)
def update_meeting(
    meeting_id: int,
    data: MeetingUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    meeting = db.get(Meeting, meeting_id, with_for_update=True)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    if meeting.status == "cancelled":
        raise HTTPException(409, "Cancelled meetings cannot be edited")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "At least one field is required")
    if any(value is None for value in changes.values()):
        raise HTTPException(422, "Meeting fields cannot be null")
    starts_at = changes.get("starts_at", meeting.starts_at)
    ends_at = changes.get("ends_at", meeting.ends_at)
    if as_utc(ends_at) <= as_utc(starts_at):
        raise HTTPException(422, "Meeting end must be after start")
    for field in list(changes):
        old = getattr(meeting, field)
        if field in {"starts_at", "ends_at"}:
            old = as_utc(old)
        if old == changes[field]:
            del changes[field]
    if not changes:
        return meeting
    for field, value in changes.items():
        setattr(meeting, field, value)
    recipients = db.scalars(
        select(MeetingAttendance.attendee_id).where(MeetingAttendance.meeting_id == meeting.id)
    ).all()
    _notify_recipients(db, meeting, recipients, "updated")
    record(db, actor.id, "meeting.updated", "meeting", meeting.id, ",".join(sorted(changes)))
    db.commit()
    db.refresh(meeting)
    return meeting


@router.get("/notificaciones", response_model=list[MeetingNotificationResponse])
def list_meeting_notifications(
    limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db), actor: User = Depends(current_user)
):
    return db.scalars(
        select(MeetingNotification)
        .where(MeetingNotification.recipient_id == actor.id)
        .order_by(MeetingNotification.created_at.desc(), MeetingNotification.id.desc())
        .limit(limit)
    ).all()


@router.put("/{meeting_id}/asistencia/{attendee_id}")
def record_meeting_attendance(
    meeting_id: int,
    attendee_id: int,
    data: MeetingAttendanceUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    if db.get(Meeting, meeting_id, with_for_update=True) is None:
        raise HTTPException(404, "Meeting not found")
    attendance = db.scalar(
        select(MeetingAttendance).where(
            MeetingAttendance.meeting_id == meeting_id,
            MeetingAttendance.attendee_id == attendee_id,
        )
    )
    if attendance is None:
        raise HTTPException(404, "User is not in the meeting's invited attendee list")
    prepared = db.scalar(
        select(OfficialMinutes.minutes_id).join(MeetingMinutes).where(MeetingMinutes.meeting_id == meeting_id)
    )
    if prepared is not None and attendance.attended != data.attended:
        raise HTTPException(409, "La asistencia está fijada en la edición oficial")
    if prepared is not None:
        return {
            "meeting_id": meeting_id,
            "attendee_id": attendee_id,
            "attended": attendance.attended,
            "recorded_at": attendance.recorded_at,
        }
    attendance.attended = data.attended
    attendance.recorded_at = datetime.now(timezone.utc)
    record(db, actor.id, "meeting.attendance_recorded", "meeting", meeting_id)
    db.commit()
    return {
        "meeting_id": meeting_id,
        "attendee_id": attendee_id,
        "attended": attendance.attended,
        "recorded_at": attendance.recorded_at,
    }


@router.post("/{meeting_id}/quorum/verificar", response_model=MeetingQuorumResponse)
def verify_meeting_quorum(
    meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    rows = db.scalars(select(MeetingAttendance).where(MeetingAttendance.meeting_id == meeting_id)).all()
    result = calculate_quorum(meeting.starts_at, rows)
    details = (
        f"phase={result['verification_phase']};members={result['member_count']};"
        f"present={result['present_count']};required={result['required_count']};verified={result['verified']}"
    )
    record(db, actor.id, "meeting.quorum_verified", "meeting", meeting_id, details)
    db.commit()
    return result


@router.get("/{meeting_id}", response_model=MeetingDetailResponse)
def get_meeting(meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    meeting = db.scalar(visible_meetings(actor).where(Meeting.id == meeting_id))
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    rows = db.execute(
        select(MeetingAttendance, User)
        .join(User, User.id == MeetingAttendance.attendee_id)
        .where(MeetingAttendance.meeting_id == meeting_id)
        .order_by(User.full_name, User.id)
    ).all()
    attendees = [
        {
            "attendee_id": attendance.attendee_id,
            "full_name": user.full_name,
            "role": user.role,
            "attended": attendance.attended,
            "invited_at": attendance.invited_at,
            "recorded_at": attendance.recorded_at,
        }
        for attendance, user in rows
    ]
    quorum = calculate_quorum(meeting.starts_at, [attendance for attendance, _ in rows])
    return {
        **MeetingResponse.model_validate(meeting).model_dump(),
        "attendees": attendees,
        "quorum": quorum,
    }


@router.put("/{meeting_id}/confirmacion")
def confirm_event(
    meeting_id: int,
    data: ConfirmationInput,
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    return confirm(db, actor, Meeting, meeting_id, data)


@router.get("/{meeting_id}/confirmaciones")
def confirmations(
    meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    if db.get(Meeting, meeting_id) is None:
        raise HTTPException(404, "Evento no encontrado")
    rows = db.scalars(
        select(MeetingAttendance.confirmation)
        .where(MeetingAttendance.meeting_id == meeting_id, MeetingAttendance.confirmation.is_not(None))
        .order_by(MeetingAttendance.id)
    )
    return list(rows)
