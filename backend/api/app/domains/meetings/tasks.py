from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.domains.meetings.ai_minutes import AGENDA, CONTROL_SECTIONS, PENDING
from app.models import MeetingMinutes, MinutesTask


def sync_tasks(db: Session, minutes: MeetingMinutes):
    """Copy only explicit lines of the reviewed FT-SST-014 commitments section."""
    db.execute(delete(MinutesTask).where(MinutesTask.minutes_id == minutes.id))
    lines = minutes.content.splitlines()
    agenda = [f"{i}. {label}" for i, label in enumerate(AGENDA.values(), 1)]
    try:
        start = lines.index(CONTROL_SECTIONS[2])
        first = lines.index(agenda[5], start) + 1
        end = lines.index(agenda[6], first)
    except ValueError:
        return
    entries = dict.fromkeys(
        line.strip() for line in lines[first:end] if line.strip() and line.strip() != PENDING
    )
    db.add_all(
        MinutesTask(minutes_id=minutes.id, position=i, description=entry)
        for i, entry in enumerate(entries, 1)
    )
