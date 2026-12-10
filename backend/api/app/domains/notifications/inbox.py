from datetime import datetime

from sqlalchemy import DateTime, case, func, literal, null, select, union_all
from sqlalchemy.orm import Session

from app.models import (
    MeetingNotification,
    ReportNotification,
    Role,
    Training,
    TrainingAttendance,
    User,
)


def upcoming_for(recipient_id: int, now: datetime):
    return (
        TrainingAttendance.employee_id == recipient_id,
        Training.status == "scheduled",
        Training.starts_at > now,
    )


def inbox_for(actor: User, now: datetime):
    meeting = MeetingNotification
    roster = TrainingAttendance
    report = ReportNotification
    no_start = null().cast(DateTime(timezone=True))
    meetings = select(
        literal("meeting").label("source"),
        meeting.id,
        case((meeting.signature_minutes_id.is_not(None), "signature_requested"), else_="convocation").label(
            "kind"
        ),
        func.coalesce(meeting.signature_minutes_id, meeting.meeting_id).label("entity_id"),
        meeting.title,
        meeting.created_at.label("notified_at"),
        no_start.label("starts_at"),
        meeting.read_at,
    ).where(meeting.recipient_id == actor.id)
    trainings = (
        select(
            literal("training"),
            roster.id,
            literal("upcoming_training"),
            Training.id,
            Training.title,
            roster.notified_at,
            Training.starts_at,
            roster.reminder_read_at,
        )
        .join_from(roster, Training, roster.training_id == Training.id)
        .where(*upcoming_for(actor.id, now))
    )
    reports = select(
        literal("report"),
        report.id,
        report.kind,
        case((report.kind == "report_created", report.report_id)),
        case(
            (report.kind == "report_created", "Nuevo autorreporte radicado"), else_="Alerta de riesgo SG-SST"
        ),
        report.created_at,
        no_start,
        report.read_at,
    ).where(report.recipient_id == actor.id)
    if actor.role != Role.ADMIN:
        reports = reports.where(report.kind == "risk_alert")
    return union_all(meetings, trainings, reports).subquery()


def notify_report_created(db: Session, report_id: int):
    admins = db.scalars(select(User.id).where(User.role == Role.ADMIN, User.is_active.is_(True)))
    db.add_all(
        ReportNotification(report_id=report_id, recipient_id=uid, kind="report_created") for uid in admins
    )


def request_signatures(db, doc, signer_ids):
    for user_id in signer_ids:
        db.add(
            MeetingNotification(
                recipient_id=user_id,
                meeting_id=doc.snapshot["meeting"]["id"],
                signature_minutes_id=doc.minutes_id,
                title="Acta pendiente de firma",
                message="Puede revisar la edición preparada y registrar su firma.",
            )
        )
