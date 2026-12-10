from typing import Literal

from pydantic import BaseModel

from app.core.timestamps import EventTime


class InboxItem(BaseModel):
    source: Literal["meeting", "training", "report"]
    id: int
    kind: Literal["convocation", "signature_requested", "upcoming_training", "report_created", "risk_alert"]
    entity_id: int | None
    title: str
    notified_at: EventTime | None
    starts_at: EventTime | None
    read_at: EventTime | None


class InboxResponse(BaseModel):
    unread_count: int
    items: list[InboxItem]
