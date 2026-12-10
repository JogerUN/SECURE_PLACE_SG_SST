"""Calendar source for institutional all-day safety inspections."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0010"
down_revision = "20261209_0009"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("safety_inspections"):
        op.create_table("safety_inspections",
                        sa.Column("id", sa.Integer(), primary_key=True),
                        sa.Column("title", sa.String(180), nullable=False),
                        sa.Column("scheduled_on", sa.Date(), nullable=False),
                        sa.Column("status", sa.String(20), nullable=False))
        op.create_index("ix_safety_inspections_scheduled_on", "safety_inspections", ["scheduled_on"])


def downgrade():
    pass
