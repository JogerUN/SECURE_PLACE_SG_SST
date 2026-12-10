from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile as MultipartFile

from app.core.audit import record
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.domains.notifications.inbox import notify_report_created
from app.domains.reports.schemas import (
    ReportCreate,
    ReportDecision,
    ReportPriority,
    ReportResponse,
    RiskAlertRecipients,
)
from app.models import ReportNotification, Role, SafetyReport, User
from app.storage.private_files import (
    private_path,
    read_private,
    read_upload,
    write_private,
)
from app.storage.validation import validate_document

router = APIRouter(prefix="/autorreportes", tags=["Safety reports"])
REPORT_TYPES = {"risk", "unsafe_condition", "unsafe_act", "incident", "sick_leave"}
DECISIONS = {"in_review", "action_plan", "closed", "approved", "rejected"}
MIME_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf"}


def visible_report(db: Session, report_id: int, user: User, *, lock=False) -> SafetyReport:
    report = db.get(SafetyReport, report_id, with_for_update=lock)
    if not report or (user.role != Role.ADMIN.value and report.reporter_id != user.id):
        raise HTTPException(404, "Report not found")
    return report


async def store_evidence(file: UploadFile, report_type: str) -> str:
    ext = MIME_EXT.get(file.content_type or "")
    if not ext:
        raise HTTPException(415, "Evidence must be a PDF, JPEG, or PNG")
    if report_type == "sick_leave" and ext != ".pdf":
        raise HTTPException(415, "Incapacity support must be a PDF")
    data = await read_upload(file, settings.MAX_UPLOAD_BYTES)
    validate_document(data, ext)
    key = f"{uuid4().hex}{ext}"
    target = private_path(key)
    write_private(target, data)
    return key


async def parse_report(request: Request):
    media = request.headers.get("content-type", "").split(";")[0].lower()
    try:
        if media == "application/json":
            return ReportCreate.model_validate(await request.json()), None
        if media == "multipart/form-data":
            async with request.form(max_files=1, max_fields=8) as form:
                fields = dict(form)
                file = fields.pop("file", None)
                data = ReportCreate.model_validate(fields)
                if data.report_type not in REPORT_TYPES or not isinstance(file, MultipartFile):
                    raise HTTPException(422, "Se requiere un tipo de reporte válido y soporte")
                return data, await store_evidence(file, data.report_type)
    except (ValidationError, ValueError, UnicodeError):
        raise HTTPException(422, "Datos del reporte inválidos") from None
    raise HTTPException(415, "Se requiere JSON o multipart/form-data")


_form_schema = ReportCreate.model_json_schema()


@router.post(
    "",
    response_model=ReportResponse,
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": _form_schema},
                "multipart/form-data": {
                    "schema": {
                        **_form_schema,
                        "properties": {
                            **_form_schema["properties"],
                            "file": {"type": "string", "format": "binary"},
                        },
                        "required": [*_form_schema["required"], "file"],
                    }
                },
            },
        }
    },
)
async def create_report(request: Request, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    data, key = await parse_report(request)
    if data.report_type not in REPORT_TYPES:
        raise HTTPException(422, "Unsupported report type")
    report = SafetyReport(
        **data.model_dump(),
        reporter_id=actor.id,
        evidence_key=key,
        reference=f"SP-{uuid4().hex[:12].upper()}",
    )
    db.add(report)
    db.flush()
    if key:
        record(db, actor.id, "report.evidence_uploaded", "safety_report", report.id)
    notify_report_created(db, report.id)
    record(db, actor.id, "report.created", "safety_report", report.id)
    db.commit()
    db.refresh(report)
    return report


@router.get("", response_model=list[ReportResponse])
def list_reports(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    query = select(SafetyReport).order_by(SafetyReport.created_at.desc())
    if actor.role != Role.ADMIN.value:
        query = query.where(SafetyReport.reporter_id == actor.id)
    return db.scalars(query).all()


@router.patch("/{report_id}/decision", response_model=ReportResponse)
def decide_report(
    report_id: int,
    data: ReportDecision,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    if data.status not in DECISIONS:
        raise HTTPException(422, "Unsupported report status")
    report = db.get(SafetyReport, report_id, with_for_update=True)
    if not report:
        raise HTTPException(404, "Report not found")
    if report.status in {"closed", "approved", "rejected"}:
        raise HTTPException(409, "Report is already resolved")
    if report.report_type == "sick_leave" and data.status == "approved":
        if not report.days_granted or not report.evidence_key:
            raise HTTPException(409, "Incapacity approval requires granted days and an EPS PDF support")
        target = private_path(report.evidence_key)
        if not target.is_file():
            raise HTTPException(409, "Soporte EPS no disponible")
        validate_document(read_private(target), ".pdf")
    report.status = data.status
    report.decision_reason = data.reason
    record(db, actor.id, "report.status_changed", "safety_report", report.id, data.status)
    db.commit()
    db.refresh(report)
    return report


@router.post("/{report_id}/evidence", status_code=201)
async def upload_evidence(
    report_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    report = visible_report(db, report_id, actor, lock=True)
    if report.status in {"approved", "rejected", "closed"}:
        raise HTTPException(409, "El soporte de un reporte resuelto está cerrado")
    key = await store_evidence(file, report.report_type)
    old_key = report.evidence_key
    report.evidence_key = key
    record(db, actor.id, "report.evidence_uploaded", "safety_report", report.id)
    db.commit()
    if old_key:
        private_path(old_key).unlink(missing_ok=True)
    return {"report_id": report.id, "evidence_available": True}


@router.get("/{report_id}/evidence")
def download_evidence(report_id: int, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    report = visible_report(db, report_id, actor)
    if not report.evidence_key:
        raise HTTPException(404, "Evidence not found")
    target = private_path(report.evidence_key)
    if not target.is_file():
        raise HTTPException(404, "Evidence not found")
    media = {v: k for k, v in MIME_EXT.items()}[target.suffix]
    return Response(
        read_private(target),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{report.reference}{target.suffix}"'},
    )


@router.patch("/{report_id}/prioridad", response_model=ReportResponse)
def set_priority(
    report_id: int,
    data: ReportPriority,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    report = db.get(SafetyReport, report_id, with_for_update=True)
    if report is None:
        raise HTTPException(404, "Report not found")
    if report.status in {"closed", "approved", "rejected"}:
        raise HTTPException(409, "Report is already resolved")
    if report.is_priority != data.is_priority:
        report.is_priority = data.is_priority
        record(db, actor.id, "report.priority_updated", "safety_report", report.id)
        db.commit()
    return report


@router.post("/{report_id}/alertas-riesgo")
def send_risk_alert(
    report_id: int,
    data: RiskAlertRecipients,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    report = db.get(SafetyReport, report_id, with_for_update=True)
    if report is None:
        raise HTTPException(404, "Report not found")
    if report.report_type == "sick_leave" or report.status in {"closed", "approved", "rejected"}:
        raise HTTPException(409, "Risk alert requires an open safety report")
    recipients = set(data.recipient_ids)
    eligible = set(db.scalars(select(User.id).where(User.id.in_(recipients), User.is_active.is_(True))))
    if eligible != recipients:
        raise HTTPException(422, "Recipients must be active users")
    existing = set(
        db.scalars(
            select(ReportNotification.recipient_id).where(
                ReportNotification.report_id == report_id,
                ReportNotification.kind == "risk_alert",
                ReportNotification.recipient_id.in_(recipients),
            )
        )
    )
    new = recipients - existing
    db.add_all(ReportNotification(report_id=report_id, recipient_id=uid, kind="risk_alert") for uid in new)
    if new:
        record(db, actor.id, "report.risk_alert_sent", "safety_report", report_id, f"recipients={len(new)}")
    db.commit()
    return {"created": len(new)}
