"""Protect identity document and private invitation contents."""
import sqlalchemy as sa
from alembic import op

from app.core.protection import ProtectedValue

revision = "20261209_0016"
down_revision = "20261209_0015"
branch_labels = depends_on = None


def upgrade():
    conn = op.get_bind()
    for name, fields in (("employee_profiles", ("cedula",)), ("copasst_meetings", ("title", "topic", "agenda", "location")),
                         ("meeting_notifications", ("message",))):
        op.execute(f"LOCK TABLE {name} IN ACCESS EXCLUSIVE MODE")
        for field in fields:
            op.execute(f"ALTER TABLE {name} ALTER COLUMN {field} TYPE text")
        table = sa.Table(name, sa.MetaData(), autoload_with=conn)
        pk, = table.primary_key.columns
        for row in conn.execute(sa.select(pk, *(table.c[f] for f in fields)).execution_options(yield_per=100)).mappings():
            values = {f: ProtectedValue(f"{name}.{f}").process_bind_param(row[f], conn.dialect) for f in fields}
            conn.execute(table.update().where(pk == row[pk.name]).values(**values))


def downgrade():
    raise RuntimeError("Restaurar el respaldo coherente para revertir el cifrado")
