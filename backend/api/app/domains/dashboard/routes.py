from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user, require_roles
from app.core.timestamps import as_utc
from app.domains.dashboard.metrics import (
    dashboard_metrics,
    month_dates,
    monthly_report,
    utc_midnight,
)
from app.domains.dashboard.schemas import (
    CalendarEvent,
    DashboardMetrics,
    InspectionCreate,
    InspectionResponse,
    MonthlyReport,
)
from app.models import (
    Meeting,
    MeetingAttendance,
    Role,
    SafetyInspection,
    Training,
    TrainingAttendance,
    User,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/metricas", response_model=DashboardMetrics)
def metrics(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    return dashboard_metrics(db, datetime.now(timezone.utc))


@router.get("/calendario", response_model=list[CalendarEvent])
def calendar(
    year: int = Query(ge=1, le=9998),
    month: int = Query(ge=1, le=12),
    category: Literal["todos", "copasst", "capacitacion", "inspeccion"] = "todos",
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    first, following = month_dates(year, month)
    start, end = utc_midnight(first), utc_midnight(following)
    events = []
    for kind, model in (("copasst", Meeting), ("capacitacion", Training)):
        if category not in ("todos", kind):
            continue
        query = select(
            model.id, model.title, model.starts_at, model.ends_at, model.status, model.requires_confirmation
        ).where(model.status != "cancelled", model.starts_at < end, model.ends_at > start)
        if model is Meeting and actor.role not in (Role.ADMIN, Role.SECRETARY):
            query = query.where(
                Meeting.id.in_(
                    select(MeetingAttendance.meeting_id).where(MeetingAttendance.attendee_id == actor.id)
                )
            )
        if model is Training and actor.role != Role.ADMIN:
            query = query.where(
                Training.id.in_(
                    select(TrainingAttendance.training_id).where(TrainingAttendance.employee_id == actor.id)
                )
            )
        for row in db.execute(query):
            events.append(
                CalendarEvent(
                    id=row.id,
                    title=row.title,
                    status=row.status,
                    requires_confirmation=row.requires_confirmation,
                    category=kind,
                    all_day=False,
                    starts_at=as_utc(row.starts_at),
                    ends_at=as_utc(row.ends_at),
                )
            )
    if category in ("todos", "inspeccion"):
        inspections = db.scalars(
            select(SafetyInspection).where(
                SafetyInspection.status != "cancelled",
                SafetyInspection.scheduled_on >= first,
                SafetyInspection.scheduled_on < following,
            )
        )
        for item in inspections:
            events.append(
                CalendarEvent(
                    id=item.id,
                    title=item.title,
                    status=item.status,
                    category="inspeccion",
                    all_day=True,
                    starts_at=utc_midnight(item.scheduled_on),
                    ends_at=utc_midnight(item.scheduled_on + timedelta(days=1)),
                )
            )
    return sorted(events, key=lambda event: (event.starts_at, event.category, event.id))


@router.post("/inspecciones", response_model=InspectionResponse, status_code=201)
def schedule_inspection(
    data: InspectionCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    inspection = SafetyInspection(**data.model_dump())
    db.add(inspection)
    db.flush()
    record(db, actor.id, "inspection.created", "safety_inspection", inspection.id)
    db.commit()
    return inspection


@router.patch("/inspecciones/{inspection_id}/cancel", response_model=InspectionResponse)
def cancel_inspection(
    inspection_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(Role.ADMIN))
):
    inspection = db.get(SafetyInspection, inspection_id, with_for_update=True)
    if inspection is None:
        raise HTTPException(404, "Inspection not found")
    if inspection.status != "cancelled":
        inspection.status = "cancelled"
        record(db, actor.id, "inspection.cancelled", "safety_inspection", inspection_id)
        db.commit()
    return inspection


@router.get("/informe-mensual", response_model=MonthlyReport)
def report_month(
    year: int = Query(ge=1, le=9998),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    return monthly_report(db, year, month)
