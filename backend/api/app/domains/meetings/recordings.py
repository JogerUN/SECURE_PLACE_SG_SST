from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import require_roles
from app.domains.meetings.permissions import MANAGERS
from app.domains.meetings.schemas import (
    MeetingTranscriptResponse,
    MeetingTranscriptUpdate,
)
from app.domains.meetings.transcription import transcribe_audio, transcript_path
from app.models import (
    AudioRecording,
    Meeting,
    MeetingTranscript,
    Role,
    User,
)
from app.storage.private_files import (
    private_path,
    read_private,
    read_upload,
    write_private,
)
from app.storage.validation import validate_audio

router = APIRouter(prefix="/reuniones", tags=["COPASST"])


def _private_audio_path(storage_key: str) -> Path:
    folder = Path(settings.UPLOAD_DIR).resolve() / "audio"
    target = private_path(storage_key)
    if target.parent != folder or not target.is_file():
        raise HTTPException(404, "Recording not found")
    return target


def _transcript_response(transcript: MeetingTranscript) -> MeetingTranscriptResponse:
    content = None
    if transcript.status in {"in_review", "approved"}:
        target = transcript_path(transcript.storage_key)
        if not target.is_file():
            raise HTTPException(404, "Transcript not found")
        content = read_private(target).decode("utf-8")
    return MeetingTranscriptResponse(
        id=transcript.id,
        meeting_id=transcript.meeting_id,
        recording_id=transcript.recording_id,
        status=transcript.status,
        content=content,
        generated_at=transcript.generated_at,
        reviewer_id=transcript.reviewer_id,
        approved_at=transcript.approved_at,
        updated_at=transcript.updated_at,
    )


@router.post("/{meeting_id}/audio", status_code=201)
async def upload_audio(
    meeting_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    ext = {"audio/mpeg": ".mp3", "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/webm": ".webm"}.get(
        file.content_type or ""
    )
    if not ext:
        raise HTTPException(415, "Audio must be MP3, WAV, or WebM")
    folder = Path(settings.UPLOAD_DIR).resolve() / "audio"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = await read_upload(file, 50_000_000)
    validate_audio(data, ext)
    stamp = datetime.now(ZoneInfo("America/Bogota")).strftime("%Y-%m-%d__%H-%M-%S")
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("select pg_advisory_xact_lock(hashtext(:stamp))"), {"stamp": stamp})
    counter = 0
    while True:
        stem = f"{stamp}__{counter:02d}"
        key = stem + ext
        if not db.scalar(
            select(AudioRecording.id).where(
                AudioRecording.storage_key.startswith("audio/" + stem + ".", autoescape=True)
            )
        ):
            try:
                write_private(folder / key, data)
                break
            except FileExistsError:
                pass
        counter += 1
    recording = AudioRecording(meeting_id=meeting.id, storage_key=f"audio/{key}", uploaded_by=actor.id)
    db.add(recording)
    db.flush()
    transcript = MeetingTranscript(
        meeting_id=meeting.id,
        recording_id=recording.id,
        storage_key=f"transcripts/{Path(key).stem}.txt",
        status="pending",
    )
    db.add(transcript)
    record(db, actor.id, "meeting.audio_uploaded", "audio_recording", recording.id)
    db.commit()
    return {"id": recording.id, "uploaded": True, "transcription_status": transcript.status}


@router.get("/{meeting_id}/audio")
def list_audio(meeting_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(*MANAGERS))):
    if not db.get(Meeting, meeting_id):
        raise HTTPException(404, "Meeting not found")
    rows = db.execute(
        select(AudioRecording, MeetingTranscript.status)
        .outerjoin(MeetingTranscript, MeetingTranscript.recording_id == AudioRecording.id)
        .where(AudioRecording.meeting_id == meeting_id, AudioRecording.removed_at.is_(None))
        .order_by(AudioRecording.uploaded_at)
    ).all()
    return [
        {"id": row.id, "uploaded_at": row.uploaded_at, "transcription_status": status or "not_requested"}
        for row, status in rows
    ]


@router.get("/{meeting_id}/audio/{recording_id}")
def download_audio(
    meeting_id: int,
    recording_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    recording = db.get(AudioRecording, recording_id)
    if not recording or recording.removed_at or recording.meeting_id != meeting_id:
        raise HTTPException(404, "Recording not found")
    target = _private_audio_path(recording.storage_key)
    return Response(
        read_private(target),
        media_type={".wav": "audio/wav", ".mp3": "audio/mpeg", ".webm": "audio/webm"}[target.suffix],
        headers={"Content-Disposition": f'attachment; filename="recording-{recording.id}{target.suffix}"'},
    )


@router.post("/{meeting_id}/audio/{recording_id}/transcribir", response_model=MeetingTranscriptResponse)
def transcribe_meeting_audio(
    meeting_id: int,
    recording_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    recording = db.scalar(
        select(AudioRecording)
        .where(AudioRecording.id == recording_id, AudioRecording.meeting_id == meeting_id)
        .with_for_update()
    )
    if recording is None or recording.removed_at:
        raise HTTPException(404, "Recording not found")
    transcript = db.scalar(select(MeetingTranscript).where(MeetingTranscript.recording_id == recording_id))
    if transcript is None:
        transcript = MeetingTranscript(
            meeting_id=meeting_id,
            recording_id=recording_id,
            storage_key=f"transcripts/{Path(recording.storage_key).stem}.txt",
            status="pending",
        )
        db.add(transcript)
        db.flush()
    if transcript.status not in {"pending", "failed"}:
        raise HTTPException(409, "Transcript is already processing or available for review")
    audio_path = _private_audio_path(recording.storage_key)
    transcript.status = "processing"
    record(db, actor.id, "meeting.transcription_started", "meeting_transcript", transcript.id)
    db.commit()

    target = transcript_path(transcript.storage_key)
    try:
        content = transcribe_audio(BytesIO(read_private(audio_path)))
        if not content.strip():
            raise ValueError("No speech detected")
        target.parent.mkdir(parents=True, exist_ok=True)
        write_private(target, content.encode(), replace=True)
        transcript.status = "in_review"
        transcript.generated_at = datetime.now(timezone.utc)
        transcript.updated_at = transcript.generated_at
        record(db, actor.id, "meeting.transcription_completed", "meeting_transcript", transcript.id)
        db.commit()
        db.refresh(transcript)
        return _transcript_response(transcript)
    except Exception as exc:
        db.rollback()
        transcript = db.get(MeetingTranscript, transcript.id)
        transcript.status = "failed"
        transcript.updated_at = datetime.now(timezone.utc)
        record(db, actor.id, "meeting.transcription_failed", "meeting_transcript", transcript.id)
        db.commit()
        raise HTTPException(503, "Local transcription failed; it can be retried") from exc


@router.get("/{meeting_id}/audio/{recording_id}/transcripcion", response_model=MeetingTranscriptResponse)
def get_meeting_transcript(
    meeting_id: int,
    recording_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    transcript = db.scalar(
        select(MeetingTranscript).where(
            MeetingTranscript.meeting_id == meeting_id, MeetingTranscript.recording_id == recording_id
        )
    )
    if transcript is None:
        raise HTTPException(404, "Transcript not found")
    return _transcript_response(transcript)


@router.patch("/{meeting_id}/audio/{recording_id}/transcripcion", response_model=MeetingTranscriptResponse)
def update_meeting_transcript(
    meeting_id: int,
    recording_id: int,
    data: MeetingTranscriptUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    transcript = db.scalar(
        select(MeetingTranscript)
        .where(MeetingTranscript.meeting_id == meeting_id, MeetingTranscript.recording_id == recording_id)
        .with_for_update()
    )
    if transcript is None:
        raise HTTPException(404, "Transcript not found")
    if transcript.status != "in_review":
        raise HTTPException(409, "Only transcripts in review can be edited")
    target = transcript_path(transcript.storage_key)
    write_private(target, data.content.encode(), replace=True)
    transcript.updated_at = datetime.now(timezone.utc)
    record(db, actor.id, "meeting.transcription_updated", "meeting_transcript", transcript.id)
    db.commit()
    db.refresh(transcript)
    return _transcript_response(transcript)


@router.post(
    "/{meeting_id}/audio/{recording_id}/transcripcion/aprobar", response_model=MeetingTranscriptResponse
)
def approve_meeting_transcript(
    meeting_id: int,
    recording_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    transcript = db.scalar(
        select(MeetingTranscript)
        .where(MeetingTranscript.meeting_id == meeting_id, MeetingTranscript.recording_id == recording_id)
        .with_for_update()
    )
    if transcript is None:
        raise HTTPException(404, "Transcript not found")
    if transcript.status != "in_review":
        raise HTTPException(409, "Transcript must be in review before approval")
    target = transcript_path(transcript.storage_key)
    if not target.is_file() or not read_private(target).decode("utf-8").strip():
        raise HTTPException(409, "Transcript content is required before approval")
    transcript.status = "approved"
    transcript.reviewer_id = actor.id
    transcript.approved_at = datetime.now(timezone.utc)
    transcript.updated_at = transcript.approved_at
    record(db, actor.id, "meeting.transcription_approved", "meeting_transcript", transcript.id)
    db.commit()
    db.refresh(transcript)
    return _transcript_response(transcript)


@router.delete("/{meeting_id}/audio/{recording_id}", status_code=204)
def remove_recording(
    meeting_id: int,
    recording_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    recording = db.get(AudioRecording, recording_id, with_for_update=True)
    if recording is None or recording.meeting_id != meeting_id:
        raise HTTPException(404, "Grabación no encontrada")
    if (
        db.scalar(select(MeetingTranscript.status).where(MeetingTranscript.recording_id == recording_id))
        == "processing"
    ):
        raise HTTPException(409, "Transcripción en curso")
    path = private_path(recording.storage_key)
    if path.parent != Path(settings.UPLOAD_DIR).resolve() / "audio":
        raise HTTPException(409, "Clave de archivo inválida")
    if not recording.removed_at:
        recording.removed_at = datetime.now(timezone.utc)
        record(db, actor.id, "meeting.audio_removed", "audio_recording", recording_id)
        db.commit()
    path.unlink(missing_ok=True)
