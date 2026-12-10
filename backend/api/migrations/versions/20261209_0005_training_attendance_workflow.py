"""Complete training editing, participant roster, and post-training attendance."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0005"
down_revision = "20261209_0004"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    training_columns = {column["name"] for column in inspector.get_columns("trainings")}
    if "attendance_open" not in training_columns:
        op.add_column(
            "trainings",
            sa.Column("attendance_open", sa.Boolean(), nullable=False, server_default=sa.false()),
        )

    if "training_attendance" not in inspector.get_table_names():
        op.create_table(
            "training_attendance",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("training_id", sa.Integer(), sa.ForeignKey("trainings.id", ondelete="CASCADE"), nullable=False),
            sa.Column("employee_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("attended", sa.Boolean(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("training_id", "employee_id", name="uq_training_attendance_training_employee"),
        )
        op.create_index("ix_training_attendance_training_id", "training_attendance", ["training_id"])
        op.create_index("ix_training_attendance_employee_id", "training_attendance", ["employee_id"])
        return

    # Never delete existing attendance data to make a constraint pass.
    duplicate = bind.execute(sa.text(
        "SELECT training_id, employee_id FROM training_attendance "
        "GROUP BY training_id, employee_id HAVING COUNT(*) > 1 LIMIT 1"
    )).first()
    if duplicate:
        raise RuntimeError(
            "Duplicate training attendance rows exist; resolve them without losing records before upgrading."
        )

    table = "training_attendance"
    columns = {column["name"]: column for column in inspector.get_columns(table)}
    if columns["attended"]["nullable"] is False:
        op.alter_column(table, "attended", existing_type=sa.Boolean(), nullable=True)
    if columns["recorded_at"]["nullable"] is False:
        op.alter_column(table, "recorded_at", existing_type=sa.DateTime(timezone=True), nullable=True)
    if columns["recorded_at"].get("default") is not None:
        op.alter_column(table, "recorded_at", existing_type=sa.DateTime(timezone=True), server_default=None)

    constraints = {item.get("name") for item in inspector.get_unique_constraints(table)}
    if "uq_training_attendance_training_employee" not in constraints:
        op.create_unique_constraint(
            "uq_training_attendance_training_employee", table, ["training_id", "employee_id"]
        )


def downgrade():
    # Keep roster and attendance records during downgrade.
    pass
