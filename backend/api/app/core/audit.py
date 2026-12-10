from sqlalchemy.orm import Session

from app.models import AuditEvent


def record(
    db: Session, actor_id: int, action: str, entity_type: str, entity_id: object, details: str | None = None
):
    db.add(
        AuditEvent(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=details,
        )
    )
