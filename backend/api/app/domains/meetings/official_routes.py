from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Literal
from urllib.parse import quote
from zipfile import ZipFile

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import require_roles
from app.core.security import verify_password
from app.core.timestamps import as_utc
from app.domains.identity.login_limits import clear_account, reserve
from app.domains.meetings.official import (
    enrollment_message,
    prepare_document,
    signature_message,
    verified_evidence,
    verify_signature,
)
from app.domains.meetings.pdf import render_page
from app.domains.meetings.permissions import MANAGERS
from app.domains.meetings.signatures import (
    KeyEnrollment,
    KeyRevocation,
    MinutesSignatureInput,
    OfficialRecord,
)
from app.domains.notifications.inbox import request_signatures
from app.models import (
    MeetingMinutes,
    MinutesSignature,
    MinutesSigningKey,
    OfficialMinutes,
    RevokedSigningKey,
    Role,
    User,
)

router = APIRouter(prefix="/reuniones", tags=["Actas oficiales"])

SIGNERS = (Role.SECRETARY, Role.COPASST_MEMBER)
COMMITTEE = (Role.ADMIN, *SIGNERS)
PRIVATE_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


def get_document(db: Session, minutes_id: int, *, lock: bool = False) -> OfficialMinutes:
    doc = db.get(OfficialMinutes, minutes_id, with_for_update=lock)
    if doc is None:
        raise HTTPException(404, "No existe una edición preparada de esta acta")
    return doc


def record_view(doc: OfficialMinutes, signatures: list, missing: list[int], actor: User) -> OfficialRecord:
    return OfficialRecord(
        status="formalized"
        if doc.finalized_at
        else ("awaiting_signatures" if missing else "ready_to_finalize"),
        version=doc.version,
        snapshot=doc.snapshot,
        snapshot_sha256=doc.snapshot_sha256,
        pdf_sha256=doc.pdf_sha256,
        prepared_by=doc.prepared_by,
        prepared_at=as_utc(doc.prepared_at),
        finalized_by=doc.finalized_by,
        finalized_at=as_utc(doc.finalized_at) if doc.finalized_at else None,
        signatures=signatures,
        missing_signer_ids=missing,
        message_to_sign=signature_message(doc, actor.id) if actor.id in missing else None,
    )


@router.post("/firmas/claves", status_code=204)
def enroll_key(
    data: KeyEnrollment,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*SIGNERS)),
):
    bucket = reserve(db, request, actor.email)
    if not verify_password(data.password.get_secret_value(), actor.password_hash):
        raise HTTPException(403, "Reautenticación fallida")
    clear_account(db, bucket)
    verify_signature(data.public_key, data.proof, enrollment_message(actor.id, data.public_key))
    existing = db.get(MinutesSigningKey, data.public_key)
    if existing is None:
        db.add(MinutesSigningKey(user_id=actor.id, public_key=data.public_key))
        record(db, actor.id, "minutes.key_registered", "user", actor.id)
        try:
            db.commit()
            return
        except IntegrityError:
            db.rollback()
            existing = db.get(MinutesSigningKey, data.public_key)
            if existing is None:
                raise
    if db.get(RevokedSigningKey, data.public_key):
        raise HTTPException(409, "Clave revocada")
    if existing.user_id != actor.id:
        raise HTTPException(409, "Clave ya vinculada a otra cuenta")
    db.commit()


@router.post("/firmas/claves/revocar", status_code=204)
def revoke_key(
    data: KeyRevocation,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*SIGNERS)),
):
    bucket = reserve(db, request, actor.email)
    if not verify_password(data.password.get_secret_value(), actor.password_hash):
        raise HTTPException(403, "Reautenticación fallida")
    clear_account(db, bucket)
    key = db.get(MinutesSigningKey, data.public_key, with_for_update=True)
    if key is None or key.user_id != actor.id:
        raise HTTPException(404, "Clave no encontrada")
    if db.get(RevokedSigningKey, key.public_key) is None:
        db.add(RevokedSigningKey(public_key=key.public_key, revoked_by=actor.id))
        record(db, actor.id, "minutes.key_revoked", "user", actor.id)
    db.commit()


@router.post("/actas/{minutes_id}/oficial/preparar", response_model=OfficialRecord)
def prepare(
    minutes_id: int,
    response: Response,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    minutes = db.get(MeetingMinutes, minutes_id, with_for_update=True)
    if minutes is None:
        raise HTTPException(404, "Acta no encontrada")
    doc = db.get(OfficialMinutes, minutes_id)
    if doc is None:
        try:
            doc = prepare_document(db, minutes, actor)
        except OSError:
            raise HTTPException(503, "Almacenamiento privado no disponible") from None
        db.add(doc)
        request_signatures(db, doc, [member["user_id"] for member in doc.snapshot["signers"]])
        record(db, actor.id, "minutes.official_prepared", "meeting_minutes", minutes_id)
        db.flush()
    _, signatures, missing = verified_evidence(db, doc)
    view = record_view(doc, signatures, missing, actor)
    db.commit()
    response.headers.update(PRIVATE_HEADERS)
    return view


def readable_document(db: Session, minutes_id: int, actor: User) -> OfficialMinutes:
    doc = get_document(db, minutes_id)
    if (
        actor.role == Role.COPASST_MEMBER
        and not doc.finalized_at
        and actor.id not in {s["user_id"] for s in doc.snapshot["signers"]}
    ):
        raise HTTPException(404, "Edición no disponible para esta cuenta")
    return doc


@router.get(
    "/actas/{minutes_id}/oficial/paginas/{numero}",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def preview(
    minutes_id: int,
    numero: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*COMMITTEE)),
):
    doc = readable_document(db, minutes_id, actor)
    pdf, _, _ = verified_evidence(db, doc)
    try:
        png, count = render_page(pdf, numero)
    except IndexError:
        raise HTTPException(404, "Página no encontrada") from None
    return Response(png, media_type="image/png", headers={**PRIVATE_HEADERS, "X-Page-Count": str(count)})


@router.get("/actas/{minutes_id}/oficial", response_model=OfficialRecord)
def consult(
    minutes_id: int,
    response: Response,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*COMMITTEE)),
):
    doc = readable_document(db, minutes_id, actor)
    _, signatures, missing = verified_evidence(db, doc)
    response.headers.update(PRIVATE_HEADERS)
    return record_view(doc, signatures, missing, actor)


@router.post("/actas/{minutes_id}/oficial/firmas", status_code=204)
def sign(
    minutes_id: int,
    data: MinutesSignatureInput,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*SIGNERS)),
):
    doc = get_document(db, minutes_id, lock=True)
    if actor.id not in {s["user_id"] for s in doc.snapshot["signers"]}:
        raise HTTPException(403, "La cuenta no figura entre los asistentes confirmados")
    _, _, missing = verified_evidence(db, doc)
    if doc.finalized_at or actor.id not in missing:
        raise HTTPException(409, "La firma ya está registrada o el expediente está cerrado")
    key = db.get(MinutesSigningKey, data.public_key, with_for_update=True)
    if key is None or key.user_id != actor.id or db.get(RevokedSigningKey, data.public_key):
        raise HTTPException(403, "Se requiere una clave registrada por el firmante")
    verify_signature(data.public_key, data.signature, signature_message(doc, actor.id))
    db.add(
        MinutesSignature(
            minutes_id=minutes_id,
            signer_id=actor.id,
            public_key=data.public_key,
            signature=data.signature,
            signed_at=datetime.now(timezone.utc),
        )
    )
    record(db, actor.id, "minutes.signed", "meeting_minutes", minutes_id)
    db.commit()


@router.post("/actas/{minutes_id}/oficial/formalizar", response_model=OfficialRecord)
def finalize(
    minutes_id: int,
    response: Response,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*MANAGERS)),
):
    doc = get_document(db, minutes_id, lock=True)
    _, signatures, missing = verified_evidence(db, doc)
    if missing:
        raise HTTPException(409, {"message": "Faltan firmas requeridas", "missing_signer_ids": missing})
    if doc.finalized_at is None:
        doc.finalized_at, doc.finalized_by = datetime.now(timezone.utc), actor.id
        record(db, actor.id, "minutes.formalized", "meeting_minutes", minutes_id)
    view = record_view(doc, signatures, missing, actor)
    db.commit()
    response.headers.update(PRIVATE_HEADERS)
    return view


@router.get(
    "/actas/{minutes_id}/oficial/descargar",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}, "application/zip": {}}}},
)
def download(
    minutes_id: int,
    formato: Literal["pdf", "expediente"] = "pdf",
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    doc = get_document(db, minutes_id)
    if not doc.finalized_at:
        raise HTTPException(409, "La descarga requiere un expediente formalizado")
    pdf, signatures, missing = verified_evidence(db, doc)
    filename = Path(doc.storage_key).name
    content, mime = pdf, "application/pdf"
    if formato == "expediente":
        out = BytesIO()
        with ZipFile(out, "w") as archive:
            archive.writestr(filename, pdf)
            archive.writestr(
                "comprobante.json", record_view(doc, signatures, missing, actor).model_dump_json()
            )
        filename, content, mime = f"acta-{minutes_id}.zip", out.getvalue(), "application/zip"
    record(db, actor.id, "minutes.official_downloaded", "meeting_minutes", minutes_id, formato)
    db.commit()
    return Response(
        content,
        media_type=mime,
        headers={
            **PRIVATE_HEADERS,
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(filename, safe=""),
        },
    )
