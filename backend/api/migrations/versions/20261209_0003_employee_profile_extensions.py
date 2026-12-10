"""Complete employee directory, six-block detail, and private photo metadata."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0003"
down_revision = "20261209_0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("employee_profiles", sa.Column("cedula", sa.String(length=50), nullable=True))
    op.add_column("employee_profiles", sa.Column("cargo", sa.String(length=150), nullable=True))
    op.add_column("employee_profiles", sa.Column("photo_key", sa.String(length=80), nullable=True))


def downgrade():
    # Keep personal data and avoid destructive downgrade behavior.
    pass
