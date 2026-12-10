"""Optional mandatory confirmation of upcoming events; retain unknown legacy responses."""
from alembic import op

revision = "20261209_0015"
down_revision = "20261209_0014"
branch_labels = depends_on = None


def upgrade():
    for table in ("trainings", "copasst_meetings"):
        op.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS requires_confirmation boolean NOT NULL DEFAULT false")
    for table in ("training_attendance", "meeting_attendance"):
        op.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS confirmation text")


def downgrade():
    raise RuntimeError("Conservar confirmaciones y restaurar el respaldo para revertir")
