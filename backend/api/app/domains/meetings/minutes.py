from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.domains.meetings import ai_minutes
from app.domains.meetings.documents import (
    archive_minutes,
    save_revision,
    source_summary_id,
)
from app.domains.meetings.permissions import MANAGERS
from app.domains.meetings.schemas import (
    MeetingRevisionResponse,
    MinutesCreate,
    MinutesResponse,
    MinutesSuggestionInput,
    MinutesSuggestionResponse,
    MinutesTaskResponse,
    MinutesUpdate,
    SummaryGeneration,
    SummaryResponse,
    SummaryUpdate,
    TaskUpdate,
)
from app.domains.meetings.tasks import sync_tasks
from app.domains.meetings.transcription import transcript_path
from app.models import (
    AuditEvent,
    Meeting,
    MeetingAttendance,
    MeetingDocumentRevision,
    MeetingMinutes,
    MeetingSummary,
    MeetingTranscript,
    MinutesSuggestion,
    MinutesTask,
    Role,
    User,
)
from app.storage.private_files import (
    read_private,
)

router = APIRouter(prefix="/reuniones", tags=["COPASST"])


@router.post("/actas", response_model=MinutesResponse, status_code=201)
def create_minutes(
    data: MinutesCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    if not db.get(Meeting, data.meeting_id):
        raise HTTPException(404, "Meeting not found")
    if db.scalar(
        select(MeetingMinutes).where(
            MeetingMinutes.meeting_id == data.meeting_id, MeetingMinutes.status != "withdrawn"
        )
    ):
        raise HTTPException(409, "Minutes already exist for this meeting")
    minutes = MeetingMinutes(meeting_id=data.meeting_id, content=data.content, reviewer_id=actor.id)
    _insert_document(db, minutes)
    sync_tasks(db, minutes)
    record(db, actor.id, "minutes.created", "meeting_minutes", minutes.id)
    db.commit()
    db.refresh(minutes)
    return minutes


@router.get("/actas", response_model=list[MinutesResponse])
def list_minutes(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    if actor.role == Role.EMPLOYEE.value:
        return []
    query = (
        select(MeetingMinutes)
        .where(MeetingMinutes.status != "withdrawn")
        .order_by(MeetingMinutes.created_at.desc())
    )
    if actor.role == Role.COPASST_MEMBER.value:
        query = query.where(MeetingMinutes.status == "approved")
    return db.scalars(query).all()


@router.patch("/actas/{minutes_id}", response_model=MinutesResponse)
def update_minutes(
    minutes_id: int,
    data: MinutesUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    minutes = db.get(MeetingMinutes, minutes_id, with_for_update=True)
    if not minutes or minutes.status == "withdrawn":
        raise HTTPException(404, "Minutes not found")
    if minutes.status == "approved":
        raise HTTPException(409, "Approved minutes are immutable")
    if data.status not in {"draft", "in_review"}:
        raise HTTPException(422, "Minutes can be saved as draft or in review")
    summary_id = source_summary_id(db, minutes.id)
    if summary_id is not None and not ai_minutes.has_minutes_structure(data.content):
        raise HTTPException(422, "Conserve la estructura del acta FT-SST-014")
    minutes.content = data.content
    minutes.status = data.status
    sync_tasks(db, minutes)
    minutes.reviewer_id = actor.id
    if summary_id is not None:
        save_revision(db, summary_id, minutes, actor.id, "updated")
    record(db, actor.id, "minutes.updated", "meeting_minutes", minutes.id, data.status)
    db.commit()
    db.refresh(minutes)
    return minutes


@router.post("/actas/{minutes_id}/aprobar", response_model=MinutesResponse)
def approve_minutes(
    minutes_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    minutes = db.get(MeetingMinutes, minutes_id, with_for_update=True)
    if not minutes or minutes.status == "withdrawn":
        raise HTTPException(404, "Minutes not found")
    if minutes.status != "in_review" or not minutes.content.strip():
        raise HTTPException(409, "Minutes must have content and be in review before approval")
    minutes.status = "approved"
    minutes.reviewer_id = actor.id
    minutes.approved_at = datetime.now(timezone.utc)
    summary_id = source_summary_id(db, minutes.id)
    if summary_id is not None:
        transcript_key = db.scalar(
            select(MeetingTranscript.storage_key)
            .join(MeetingSummary, MeetingSummary.transcript_id == MeetingTranscript.id)
            .where(MeetingSummary.id == summary_id)
        )
        try:
            storage_key = archive_minutes(transcript_key, minutes.content)
        except OSError:
            db.rollback()
            raise HTTPException(503, "No se pudo archivar el acta aprobada") from None
        save_revision(db, summary_id, minutes, actor.id, "approved", storage_key=storage_key)
    record(db, actor.id, "minutes.approved", "meeting_minutes", minutes.id)
    db.commit()
    db.refresh(minutes)
    return minutes


@router.get("/actas/{minutes_id}", response_model=MinutesResponse)
def get_minutes(minutes_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    minutes = db.get(MeetingMinutes, minutes_id)
    if (
        not minutes
        or minutes.status == "withdrawn"
        or (minutes.status != "approved" and actor.role not in {Role.ADMIN.value, Role.SECRETARY.value})
    ):
        raise HTTPException(404, "Minutes not found")
    if actor.role == Role.EMPLOYEE.value:
        raise HTTPException(404, "Minutes not found")
    return minutes


def _insert_document(db: Session, document: MeetingMinutes | MeetingSummary) -> None:
    meeting_id = document.meeting_id
    db.add(document)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        table = type(document)
        if db.scalar(select(table.id).where(table.meeting_id == meeting_id)) is not None:
            raise HTTPException(409, "Ya existe un documento de este tipo para la reunión") from None
        raise


def _approved_text(db: Session, meeting_id: int, transcript_id: int) -> str:
    transcript = db.scalar(
        select(MeetingTranscript).where(
            MeetingTranscript.meeting_id == meeting_id, MeetingTranscript.id == transcript_id
        )
    )
    if transcript is None:
        raise HTTPException(404, "Transcripción no encontrada")
    if transcript.status != "approved":
        raise HTTPException(409, "Se requiere una transcripción aprobada")
    path = transcript_path(transcript.storage_key)
    try:
        if path.stat().st_size > 4 * settings.LLM_MAX_INPUT_CHARS:
            raise HTTPException(413, "La transcripción excede el límite del modelo local")
        return read_private(path).decode("utf-8")
    except (OSError, UnicodeError):
        raise HTTPException(409, "Texto aprobado no disponible") from None


def _get_summary(db: Session, meeting_id: int, lock: bool = False) -> MeetingSummary:
    query = select(MeetingSummary).where(MeetingSummary.meeting_id == meeting_id)
    summary = db.scalar(query.with_for_update() if lock else query)
    if summary is None:
        raise HTTPException(404, "Resumen no encontrado")
    return summary


def _generation_error(
    db: Session, actor: User, meeting_id: int, action: str, exc: ai_minutes.GenerationError
):
    record(db, actor.id, action, "meeting", meeting_id, f"http_status={exc.status}")
    db.commit()
    return HTTPException(exc.status, str(exc))


@router.post("/{meeting_id}/resumen/generar", response_model=SummaryResponse, status_code=201)
def generate_summary(
    meeting_id: int,
    data: SummaryGeneration,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    text = _approved_text(db, meeting_id, data.transcript_id)
    if db.scalar(select(MeetingSummary.id).where(MeetingSummary.meeting_id == meeting_id)):
        raise HTTPException(409, "Ya existe un resumen para la reunión")
    try:
        content = ai_minutes.executive_summary(text)
        if len(content) > 50000:
            raise ai_minutes.GenerationError(413, "El resumen supera la longitud editable")
    except ai_minutes.GenerationError as exc:
        raise _generation_error(db, actor, meeting_id, "summary.generation_failed", exc) from None
    summary = MeetingSummary(
        meeting_id=meeting_id, transcript_id=data.transcript_id, content=content, status="draft"
    )
    _insert_document(db, summary)
    save_revision(db, summary.id, summary, actor.id, "generated", settings.LLM_MODEL)
    record(db, actor.id, "summary.generated", "meeting_summary", summary.id)
    db.commit()
    return summary


@router.get("/{meeting_id}/resumen", response_model=SummaryResponse)
def get_summary(meeting_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(*MANAGERS))):
    return _get_summary(db, meeting_id)


@router.patch("/{meeting_id}/resumen", response_model=SummaryResponse)
def edit_summary(
    meeting_id: int,
    data: SummaryUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    summary = _get_summary(db, meeting_id, lock=True)
    if summary.status == "approved":
        raise HTTPException(409, "El resumen aprobado es inmutable")
    if not data.content.strip():
        raise HTTPException(422, "Se requiere contenido")
    summary.content, summary.status, summary.reviewer_id = data.content, data.status, actor.id
    save_revision(db, summary.id, summary, actor.id, "updated")
    record(db, actor.id, "summary.updated", "meeting_summary", summary.id, data.status)
    db.commit()
    return summary


@router.post("/{meeting_id}/resumen/aprobar", response_model=SummaryResponse)
def approve_summary(
    meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    summary = _get_summary(db, meeting_id, lock=True)
    if summary.status != "in_review":
        raise HTTPException(409, "El resumen debe estar en revisión")
    summary.status, summary.reviewer_id, summary.approved_at = (
        "approved",
        actor.id,
        datetime.now(timezone.utc),
    )
    save_revision(db, summary.id, summary, actor.id, "approved")
    record(db, actor.id, "summary.approved", "meeting_summary", summary.id)
    db.commit()
    return summary


@router.post("/{meeting_id}/acta/generar", response_model=MinutesResponse, status_code=201)
def generate_minutes(
    meeting_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    if db.scalar(
        select(MeetingMinutes.id).where(
            MeetingMinutes.meeting_id == meeting_id, MeetingMinutes.status != "withdrawn"
        )
    ):
        raise HTTPException(409, "Ya existe un acta para la reunión")
    summary = _get_summary(db, meeting_id)
    if summary.status != "approved":
        raise HTTPException(409, "Se requiere un resumen aprobado")
    transcript = _approved_text(db, meeting_id, summary.transcript_id)
    meeting = db.get(Meeting, meeting_id)
    latest_quorum = db.scalar(
        select(AuditEvent)
        .where(
            AuditEvent.action == "meeting.quorum_verified",
            AuditEvent.entity_type == "meeting",
            AuditEvent.entity_id == str(meeting_id),
        )
        .order_by(AuditEvent.id.desc())
        .limit(1)
    )
    metadata = {
        "Título": meeting.title,
        "Tipo": meeting.meeting_type,
        "Modalidad": meeting.modality,
        "Fecha y hora inicial programada": meeting.starts_at.isoformat(),
        "Fecha y hora final programada": meeting.ends_at.isoformat(),
        "Lugar": meeting.location,
        "Tema": meeting.topic,
        "Orden del día de la convocatoria": meeting.agenda,
        "Quórum (última verificación registrada)": latest_quorum.details if latest_quorum else None,
    }
    present = db.scalars(
        select(User.full_name)
        .join(MeetingAttendance, MeetingAttendance.attendee_id == User.id)
        .where(MeetingAttendance.meeting_id == meeting_id, MeetingAttendance.attended.is_(True))
        .order_by(User.id)
    )
    # Attendance is historical; the current account role cannot establish the office held at the meeting.
    attendees = [(name, ai_minutes.PENDING) for name in present]
    try:
        content = ai_minutes.minutes_draft(transcript, summary.content, metadata, attendees)
        if len(content) > 50000:
            raise ai_minutes.GenerationError(413, "El acta supera la longitud editable")
    except ai_minutes.GenerationError as exc:
        raise _generation_error(db, actor, meeting_id, "minutes.generation_failed", exc) from None
    minutes = MeetingMinutes(meeting_id=meeting_id, content=content, status="draft")
    _insert_document(db, minutes)
    sync_tasks(db, minutes)
    save_revision(db, summary.id, minutes, actor.id, "generated", settings.LLM_MODEL)
    record(db, actor.id, "minutes.generated", "meeting_minutes", minutes.id)
    db.commit()
    return minutes


@router.get("/{meeting_id}/documentos/versiones", response_model=list[MeetingRevisionResponse])
def document_history(
    meeting_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(*MANAGERS))
):
    summary = _get_summary(db, meeting_id)
    return db.scalars(
        select(MeetingDocumentRevision)
        .where(MeetingDocumentRevision.summary_id == summary.id)
        .order_by(MeetingDocumentRevision.id)
    ).all()


@router.delete("/actas/{minutes_id}", status_code=204)
def withdraw_draft(
    minutes_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    minutes = db.get(MeetingMinutes, minutes_id, with_for_update=True)
    if minutes is None:
        raise HTTPException(404, "Acta no encontrada")
    if minutes.status == "withdrawn":
        return
    if minutes.status not in ("draft", "in_review"):
        raise HTTPException(409, "Solo se pueden retirar borradores y actas en revisión")
    minutes.status = "withdrawn"
    record(db, actor.id, "minutes.withdrawn", "meeting_minutes", minutes.id)
    db.commit()


@router.get("/actas/{minutes_id}/tareas", response_model=list[MinutesTaskResponse])
def list_tasks(minutes_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    get_minutes(minutes_id, db, actor)
    return db.scalars(
        select(MinutesTask).where(MinutesTask.minutes_id == minutes_id).order_by(MinutesTask.position)
    ).all()


@router.patch("/actas/{minutes_id}/tareas/{task_id}", response_model=MinutesTaskResponse)
def update_task(
    minutes_id: int,
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    minutes = get_minutes(minutes_id, db, actor)
    if minutes.status != "approved":
        raise HTTPException(409, "Se requiere el compromiso aprobado")
    task = db.get(MinutesTask, task_id, with_for_update=True)
    if task is None or task.minutes_id != minutes_id:
        raise HTTPException(404, "Compromiso no encontrado")
    if task.completed != data.completed:
        task.completed = data.completed
        record(db, actor.id, "minutes.task_updated", "minutes_task", task.id, str(data.completed))
        db.commit()
    return task


@router.post("/{meeting_id}/acta/sugerencias", status_code=204)
def suggest_correction(
    meeting_id: int,
    data: MinutesSuggestionInput,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.COPASST_MEMBER, Role.SECRETARY)),
):
    invitation = db.scalar(
        select(MeetingAttendance.id).where(
            MeetingAttendance.meeting_id == meeting_id, MeetingAttendance.attendee_id == actor.id
        )
    )
    if invitation is None:
        raise HTTPException(404, "Convocatoria no encontrada")
    draft = db.scalar(
        select(MeetingMinutes)
        .where(MeetingMinutes.meeting_id == meeting_id, MeetingMinutes.status.in_(("draft", "in_review")))
        .with_for_update()
    )
    if draft is None:
        raise HTTPException(409, "La reunión no tiene un borrador abierto")
    db.add(MinutesSuggestion(minutes_id=draft.id, author_id=actor.id, content=data.content.strip()))
    record(db, actor.id, "minutes.correction_suggested", "meeting_minutes", draft.id)
    db.commit()


@router.get("/actas/{minutes_id}/sugerencias", response_model=list[MinutesSuggestionResponse])
def list_corrections(
    minutes_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*MANAGERS))
):
    get_minutes(minutes_id, db, actor)
    return db.scalars(
        select(MinutesSuggestion)
        .where(MinutesSuggestion.minutes_id == minutes_id)
        .order_by(MinutesSuggestion.id)
    ).all()
