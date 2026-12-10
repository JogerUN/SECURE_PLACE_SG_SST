"""Retain withdrawn drafts and recording provenance; derive existing structured commitments."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

from app.domains.meetings.tasks import sync_tasks
from app.models import MeetingMinutes

revision = "20261209_0014"
down_revision = "20261209_0013"
branch_labels = depends_on = None


def upgrade():
    conn = op.get_bind()
    op.execute("ALTER TABLE audio_recordings ADD COLUMN IF NOT EXISTS removed_at timestamptz")
    for constraint in sa.inspect(conn).get_unique_constraints("meeting_minutes"):
        if constraint["column_names"] == ["meeting_id"]:
            op.drop_constraint(constraint["name"], "meeting_minutes", type_="unique")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_active_minutes_meeting ON meeting_minutes(meeting_id) "
               "WHERE status <> 'withdrawn'")
    with Session(bind=conn) as db:
        for acta in db.scalars(sa.select(MeetingMinutes).execution_options(yield_per=100)):
            sync_tasks(db, acta)
            db.flush()


def downgrade():
    raise RuntimeError("Conservar historial y restaurar desde un respaldo coherente")
