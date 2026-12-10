import hashlib
import json
from uuid import uuid4

from fastapi import HTTPException
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timestamps import as_utc
from app.domains.meetings.documents import (
    private_document_path,
    publish_document,
    source_summary_id,
)
from app.domains.meetings.pdf import render_official_pdf
from app.models import (
    AuditEvent,
    Meeting,
    MeetingAttendance,
    MeetingDocumentRevision,
    MeetingMinutes,
    MinutesSignature,
    MinutesSigningKey,
    OfficialMinutes,
    User,
)
from app.storage.private_files import read_private


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot_digest(snapshot: dict) -> str:
    return digest(
        json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    )


def enrollment_message(user_id: int, key: str) -> str:
    return f"Secure Place COPASST/key/v1\nuser={user_id}\npublic_key={key}\n"


def signature_message(doc: OfficialMinutes, user_id: int) -> str:
    return (
        f"Secure Place COPASST/minutes/v1\nversion={doc.version}\nminutes={doc.minutes_id}\n"
        f"signer={user_id}\nsnapshot_sha256={doc.snapshot_sha256}\npdf_sha256={doc.pdf_sha256}\n"
    )


def verify_signature(public_key: str, signature: str, message: str):
    try:
        VerifyKey(bytes.fromhex(public_key)).verify(message.encode("utf-8"), bytes.fromhex(signature))
    except (ValueError, BadSignatureError):
        raise HTTPException(409, "Firma digital inválida para esta cuenta y edición") from None


def prepare_document(db: Session, minutes: MeetingMinutes, actor: User) -> OfficialMinutes:
    if (
        minutes.status != "approved"
        or not minutes.approved_at
        or not minutes.reviewer_id
        or not minutes.content.strip()
    ):
        raise HTTPException(409, "Se requiere un acta con contenido y aprobación identificable")
    meeting = db.get(Meeting, minutes.meeting_id, with_for_update=True)
    signers = db.execute(
        select(User.id, User.full_name)
        .join(MeetingAttendance, MeetingAttendance.attendee_id == User.id)
        .where(MeetingAttendance.meeting_id == meeting.id, MeetingAttendance.attended.is_(True))
        .order_by(User.id)
    ).all()
    if not signers:
        raise HTTPException(409, "Falta registrar la asistencia confirmada de los convocados")
    revision = db.scalar(
        select(MeetingDocumentRevision).where(
            MeetingDocumentRevision.minutes_id == minutes.id, MeetingDocumentRevision.action == "approved"
        )
    )
    filename = f"acta-{minutes.id}.pdf"
    if source_summary_id(db, minutes.id) is not None:
        if not revision or not revision.storage_key or revision.content != minutes.content:
            raise HTTPException(409, "La versión aprobada de fase 5B no coincide")
        archive = private_document_path(revision.storage_key, "minutes")
        if read_private(archive) != minutes.content.encode("utf-8"):
            raise HTTPException(409, "El archivo aprobado de fase 5B no coincide")
        filename = archive.with_suffix(".pdf").name
    quorum = db.scalar(
        select(AuditEvent.details)
        .where(
            AuditEvent.action == "meeting.quorum_verified",
            AuditEvent.entity_type == "meeting",
            AuditEvent.entity_id == str(meeting.id),
            AuditEvent.occurred_at <= minutes.approved_at,
        )
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .limit(1)
    )
    version = str(uuid4())
    snapshot = {
        "version": version,
        "format": "FT-SST-014 v002",
        "minutes_id": minutes.id,
        "approved_revision_id": revision.id if revision else None,
        "approved_at": as_utc(minutes.approved_at).isoformat(),
        "approved_by": minutes.reviewer_id,
        "approver_name": db.get(User, minutes.reviewer_id).full_name,
        "content": minutes.content,
        "meeting": {
            "id": meeting.id,
            "title": meeting.title,
            "location": meeting.location,
            "type": meeting.meeting_type,
            "modality": meeting.modality,
            "quorum_at_approval": quorum,
            "topic": meeting.topic,
            "agenda": meeting.agenda,
            "starts_at": as_utc(meeting.starts_at).isoformat(),
            "ends_at": as_utc(meeting.ends_at).isoformat(),
        },
        "signers": [{"user_id": uid, "name": name} for uid, name in signers],
    }
    pdf = render_official_pdf(snapshot)
    key = publish_document("official-minutes", filename, pdf, readonly=True)
    return OfficialMinutes(
        minutes_id=minutes.id,
        version=version,
        snapshot=snapshot,
        snapshot_sha256=snapshot_digest(snapshot),
        pdf_sha256=digest(pdf),
        storage_key=key,
        prepared_by=actor.id,
    )


def verified_evidence(db: Session, doc: OfficialMinutes):
    if snapshot_digest(doc.snapshot) != doc.snapshot_sha256 or doc.version != doc.snapshot["version"]:
        raise HTTPException(409, "Fallo de integridad en la edición archivada")
    minutes = db.get(MeetingMinutes, doc.minutes_id)
    if (
        minutes is None
        or minutes.status != "approved"
        or minutes.content != doc.snapshot["content"]
        or minutes.reviewer_id != doc.snapshot["approved_by"]
        or not minutes.approved_at
        or as_utc(minutes.approved_at).isoformat() != doc.snapshot["approved_at"]
        or minutes.meeting_id != doc.snapshot["meeting"]["id"]
        or minutes.id != doc.snapshot["minutes_id"]
    ):
        raise HTTPException(409, "El registro de aprobación difiere de la edición archivada")
    try:
        path = private_document_path(doc.storage_key, "official-minutes")
        pdf = read_private(path)
    except OSError:
        raise HTTPException(503, "Archivo privado no disponible") from None
    if path.parent.name != doc.pdf_sha256 or digest(pdf) != doc.pdf_sha256:
        raise HTTPException(409, "Fallo de integridad del PDF")
    required = {s["user_id"] for s in doc.snapshot["signers"]}
    signatures = db.execute(
        select(MinutesSignature, MinutesSigningKey.user_id)
        .join(MinutesSigningKey, MinutesSigningKey.public_key == MinutesSignature.public_key)
        .where(MinutesSignature.minutes_id == doc.minutes_id)
        .order_by(MinutesSignature.signer_id)
    ).all()
    signed = set()
    receipt = []
    for sig, owner_id in signatures:
        if sig.signer_id not in required or sig.signer_id != owner_id:
            raise HTTPException(409, "Identidad de firma inconsistente")
        message = signature_message(doc, sig.signer_id)
        verify_signature(sig.public_key, sig.signature, message)
        signed.add(sig.signer_id)
        receipt.append(
            {
                "user_id": sig.signer_id,
                "public_key": sig.public_key,
                "signature": sig.signature,
                "signed_at": as_utc(sig.signed_at),
                "signed_message": message,
            }
        )
    missing = sorted(required - signed)
    if doc.finalized_at and missing:
        raise HTTPException(409, "Faltan firmas del documento formalizado")
    return pdf, receipt, missing
