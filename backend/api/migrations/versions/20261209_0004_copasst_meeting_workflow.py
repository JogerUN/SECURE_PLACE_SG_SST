"""Complete COPASST meeting convocations, attendance, and notifications."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0004"
down_revision = "20261209_0003"
branch_labels = None
depends_on = None


def upgrade():
    # Existing meetings retain their current data; new API-created meetings require both values.
    inspector = sa.inspect(op.get_bind())
    existing_columns = {column["name"] for column in inspector.get_columns("copasst_meetings")}
    if "meeting_type" not in existing_columns:
        op.add_column("copasst_meetings", sa.Column("meeting_type", sa.String(length=20), nullable=True))
    if "modality" not in existing_columns:
        op.add_column("copasst_meetings", sa.Column("modality", sa.String(length=80), nullable=True))
    op.create_table(
        "meeting_attendance",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("copasst_meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attendee_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("attended", sa.Boolean(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("meeting_id", "attendee_id", name="uq_meeting_attendance_meeting_attendee"),
    )
    op.create_index("ix_meeting_attendance_meeting_id", "meeting_attendance", ["meeting_id"])
    op.create_index("ix_meeting_attendance_attendee_id", "meeting_attendance", ["attendee_id"])
    op.create_table(
        "meeting_notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipient_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("copasst_meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_meeting_notifications_recipient_id", "meeting_notifications", ["recipient_id"])
    op.create_index("ix_meeting_notifications_meeting_id", "meeting_notifications", ["meeting_id"])
    op.create_index("ix_meeting_notifications_created_at", "meeting_notifications", ["created_at"])


def downgrade():
    # Retain meeting, attendance, and notification records on downgrade.
    pass
