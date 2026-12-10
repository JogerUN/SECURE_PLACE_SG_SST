"""Create the MVP domain schema while retaining the existing users table."""
from alembic import op

from app.models import Base

revision = "20261208_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Existing deployments may already contain the original users table; create_all
    # only adds missing tables and never alters or drops existing records.
    # Keep phase-specific tables out of the baseline so their own migrations can
    # create them in order on clean installations.
    baseline_tables = [
        table for table in Base.metadata.sorted_tables
        if table.name not in {"employee_profiles", "meeting_attendance", "meeting_notifications", "training_attendance", "meeting_transcripts",
                              "meeting_summaries", "meeting_document_revisions", "safety_inspections", "report_notifications",
                              "minutes_signing_keys", "official_minutes", "minutes_signatures", "auth_attempts", "revoked_signing_keys", "minutes_tasks", "minutes_suggestions"}
    ]
    Base.metadata.create_all(bind=op.get_bind(), tables=baseline_tables, checkfirst=True)


def downgrade():
    # Deliberately retain application data. Destructive rollback requires an explicit
    # reviewed migration and backup policy.
    pass
