"""Add granted days to incapacity reports."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0006"
down_revision = "20261209_0005"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("safety_reports")}
    if "days_granted" not in columns:
        op.add_column("safety_reports", sa.Column("days_granted", sa.Integer(), nullable=True))


def downgrade():
    # Keep report data during downgrade.
    pass
