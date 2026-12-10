"""Private draft suggestions and a recipient notice for each outstanding signature."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

from app.domains.notifications.inbox import request_signatures
from app.models import MinutesSignature, MinutesSuggestion, OfficialMinutes

revision = "20261209_0017"
down_revision = "20261209_0016"
branch_labels = depends_on = None


def upgrade():
    conn = op.get_bind()
    op.add_column("meeting_notifications", sa.Column("signature_minutes_id", sa.Integer(),
                                                    sa.ForeignKey("meeting_minutes.id")))
    op.create_unique_constraint("uq_signature_notice_recipient", "meeting_notifications",
                                ["signature_minutes_id", "recipient_id"])
    MinutesSuggestion.__table__.create(conn)
    with Session(bind=conn) as db:
        pending = sa.select(OfficialMinutes).where(OfficialMinutes.finalized_at.is_(None))
        for doc in db.scalars(pending.execution_options(yield_per=100)):
            signed = set(db.scalars(sa.select(MinutesSignature.signer_id).where(
                MinutesSignature.minutes_id == doc.minutes_id)))
            request_signatures(db, doc, [s["user_id"] for s in doc.snapshot["signers"] if s["user_id"] not in signed])
            db.flush()


def downgrade():
    raise RuntimeError("Restaurar el respaldo coherente para conservar el historial de revisión")
