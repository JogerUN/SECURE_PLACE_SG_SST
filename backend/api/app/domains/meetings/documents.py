from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import MeetingDocumentRevision, MeetingMinutes, MeetingSummary
from app.storage.private_files import read_private, write_private


def save_revision(
    db: Session,
    summary_id: int,
    document: MeetingSummary | MeetingMinutes,
    actor_id: int,
    action: str,
    model: str | None = None,
    storage_key: str | None = None,
) -> None:
    db.add(
        MeetingDocumentRevision(
            summary_id=summary_id,
            minutes_id=document.id if isinstance(document, MeetingMinutes) else None,
            actor_id=actor_id,
            action=action,
            model=model,
            storage_key=storage_key,
            content=document.content,
            status=document.status,
        )
    )


def source_summary_id(db: Session, minutes_id: int) -> int | None:
    return db.scalar(
        select(MeetingDocumentRevision.summary_id)
        .where(MeetingDocumentRevision.minutes_id == minutes_id)
        .limit(1)
    )


def archive_minutes(transcript_key: str, content: str) -> str:
    """Publish complete bytes without replacing another file, including on a retry."""
    return publish_document("minutes", Path(transcript_key).name, content.encode("utf-8"))


def private_document_path(key: str, collection: str) -> Path:
    relative = Path(key)
    if len(relative.parts) != 3 or relative.parts[0] != collection or ".." in relative.parts:
        raise OSError("Invalid archive key")
    target = Path(settings.UPLOAD_DIR).resolve() / relative
    if target != target.resolve():
        raise OSError("Invalid archive path")
    return target


def publish_document(collection: str, filename: str, data: bytes, *, readonly: bool = False) -> str:
    key = Path(collection) / sha256(data).hexdigest() / filename
    target = private_document_path(str(key), collection)
    try:
        write_private(target, data, readonly=readonly)
    except FileExistsError:
        if read_private(target) != data:
            raise OSError("Conflicto al archivar el documento") from None
    return str(key)
