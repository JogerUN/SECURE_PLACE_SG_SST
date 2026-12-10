from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import current_user
from app.domains.notifications.inbox import inbox_for
from app.domains.notifications.schemas import InboxResponse
from app.models import MeetingNotification, ReportNotification, TrainingAttendance, User

router = APIRouter(prefix="/notificaciones", tags=["Notificaciones"])


@router.get("", response_model=InboxResponse)
def inbox(
    limit: int = Query(4, ge=1, le=4),
    offset: int = Query(0, ge=0),
    unread_only: bool = False,
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    source = inbox_for(actor, datetime.now(timezone.utc))
    unread = source.c.read_at.is_(None)
    count = db.scalar(select(func.count()).select_from(source).where(unread))
    query = select(source)
    if unread_only:
        query = query.where(unread)
    items = (
        db.execute(
            query.order_by(source.c.notified_at.desc().nulls_last(), source.c.source, source.c.id.desc())
            .offset(offset)
            .limit(limit)
        )
        .mappings()
        .all()
    )
    return {"unread_count": count, "items": items}


@router.put("/{source}/{notice_id}/leida", status_code=204)
def mark_read(
    source: Literal["meeting", "training", "report"],
    notice_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(current_user),
):
    now = datetime.now(timezone.utc)
    inbox = inbox_for(actor, now)
    visible = select(inbox.c.id).where(inbox.c.source == source, inbox.c.id == notice_id)
    model, field = {
        "meeting": (MeetingNotification, MeetingNotification.read_at),
        "training": (TrainingAttendance, TrainingAttendance.reminder_read_at),
        "report": (ReportNotification, ReportNotification.read_at),
    }[source]
    result = db.execute(
        update(model)
        .where(model.id.in_(visible), field.is_(None))
        .values({field: now})
        .execution_options(synchronize_session=False)
    )
    if result.rowcount:
        record(db, actor.id, "notification.read", source + "_notice", notice_id)
        db.commit()
    elif db.scalar(visible) is None:
        raise HTTPException(404, "Notification not found")
    return Response(status_code=204)
