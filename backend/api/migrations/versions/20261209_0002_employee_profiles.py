"""Add employee profiles linked to existing user accounts."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0002"
down_revision = "20261208_0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "employee_profiles",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("nombres", sa.String(length=100), nullable=False),
        sa.Column("apellidos", sa.String(length=100), nullable=False),
        sa.Column("datos_sociodemograficos", sa.JSON(), nullable=True),
        sa.Column("datos_salud", sa.JSON(), nullable=True),
        sa.Column("contrato_modalidad", sa.JSON(), nullable=True),
        sa.Column("arl_info", sa.JSON(), nullable=True),
        sa.Column("datos_psicosociales", sa.JSON(), nullable=True),
    )


def downgrade():
    # Preserve profile data on downgrade; schema removal requires a separately reviewed action.
    pass
