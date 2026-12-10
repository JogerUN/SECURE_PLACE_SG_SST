"""Record explicit triage. Existing reports retain unknown priority."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0009"
down_revision = "20261209_0008"
branch_labels = None
depends_on = None


def upgrade():
    # The historical baseline creates safety_reports from the installed ORM on fresh DBs.
    columns = sa.inspect(op.get_bind()).get_columns("safety_reports")
    if not any(column["name"] == "is_priority" for column in columns):
        op.add_column("safety_reports", sa.Column("is_priority", sa.Boolean(), nullable=True))


def downgrade():
    pass
