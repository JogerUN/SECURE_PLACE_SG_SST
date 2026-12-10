"""Add executive summaries and private revision history, preserving existing minutes."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0008"
down_revision = "20261209_0007"
branch_labels = None
depends_on = None


def upgrade():
    tables = sa.inspect(op.get_bind()).get_table_names()
    if "meeting_summaries" not in tables:
        op.create_table(
            "meeting_summaries",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("copasst_meetings.id"), unique=True, nullable=False),
            sa.Column("transcript_id", sa.Integer(), sa.ForeignKey("meeting_transcripts.id"), unique=True, nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id")),
            sa.Column("approved_at", sa.DateTime(timezone=True)),
        )
    if "meeting_document_revisions" not in tables:
        op.create_table(
            "meeting_document_revisions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("summary_id", sa.Integer(), sa.ForeignKey("meeting_summaries.id"), nullable=False),
            sa.Column("minutes_id", sa.Integer(), sa.ForeignKey("meeting_minutes.id")),
            sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("action", sa.String(20), nullable=False),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("model", sa.String(160)),
            sa.Column("storage_key", sa.String(255)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        for column in ("summary_id", "minutes_id"):
            op.create_index(f"ix_meeting_document_revisions_{column}", "meeting_document_revisions", [column])


def downgrade():
    # As for 5A, keep existing documents and their history.
    pass
