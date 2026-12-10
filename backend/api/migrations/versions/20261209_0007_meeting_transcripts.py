"""Index private COPASST meeting transcript files and review state."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0007"
down_revision = "20261209_0006"
branch_labels = None
depends_on = None


def upgrade():
    if "meeting_transcripts" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "meeting_transcripts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("copasst_meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recording_id", sa.Integer(), sa.ForeignKey("audio_recordings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_key", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("recording_id", name="uq_meeting_transcripts_recording_id"),
        sa.UniqueConstraint("storage_key", name="uq_meeting_transcripts_storage_key"),
    )
    op.create_index("ix_meeting_transcripts_meeting_id", "meeting_transcripts", ["meeting_id"])
    op.create_index("ix_meeting_transcripts_status", "meeting_transcripts", ["status"])


def downgrade():
    # Keep transcription metadata and files during downgrade.
    pass
