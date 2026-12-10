"""Add recipient read state to original notices and index new report alerts."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0011"
down_revision = "20261209_0010"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    timestamp = sa.DateTime(timezone=True)
    for table, name in (("meeting_notifications", "read_at"), ("training_attendance", "reminder_read_at"),
                        ("training_attendance", "notified_at")):
        if name not in {c["name"] for c in inspector.get_columns(table)}:
            op.add_column(table, sa.Column(name, timestamp, nullable=True))
    # Set the default after adding the column to avoid inventing delivery dates for legacy rows.
    op.alter_column("training_attendance", "notified_at", server_default=sa.func.now())
    if not inspector.has_table("report_notifications"):
        op.create_table(
            "report_notifications",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("recipient_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("report_id", sa.Integer(), sa.ForeignKey("safety_reports.id", ondelete="CASCADE"), nullable=False),
            sa.Column("kind", sa.String(24), nullable=False),
            sa.Column("created_at", timestamp, nullable=False, server_default=sa.func.now()),
            sa.Column("read_at", timestamp),
            sa.UniqueConstraint("report_id", "recipient_id", "kind", name="uq_report_notice_recipient_kind"),
        )
        op.create_index("ix_report_notifications_recipient_id", "report_notifications", ["recipient_id"])


def downgrade():
    pass
