"""Encrypt protected fields, retain signatures, and add final MVP state."""
import sqlalchemy as sa
from alembic import op

from app.core.protection import PROTECTED_COLUMNS, ProtectedValue, load_keyring
from app.models import AuthAttempt, MinutesTask, RevokedSigningKey

revision = "20261209_0013"
down_revision = "20261209_0012"
branch_labels = depends_on = None


def upgrade():
    load_keyring()
    conn = op.get_bind()
    if conn.dialect.name != "postgresql":
        raise RuntimeError("La migración de custodia requiere PostgreSQL")
    # Transactional DDL and locks keep the old format or the complete new format on error.
    op.execute("LOCK TABLE employee_profiles, safety_reports, meeting_minutes, meeting_summaries, "
               "meeting_document_revisions, official_minutes IN ACCESS EXCLUSIVE MODE")
    op.execute("ALTER TABLE meeting_minutes DISABLE TRIGGER protect_official_source")
    op.execute("ALTER TABLE official_minutes DISABLE TRIGGER protect_evidence")
    for col in ("classification", "location", "days_granted"):
        op.execute(f"ALTER TABLE safety_reports ALTER COLUMN {col} TYPE text USING {col}::text")
    for name, fields in PROTECTED_COLUMNS.items():
        table = sa.Table(name, sa.MetaData(), autoload_with=conn)
        pk, = table.primary_key.columns
        last = None
        while True:
            query = sa.select(pk, *(table.c[f] for f in fields)).order_by(pk).limit(100)
            rows = conn.execute(query if last is None else query.where(pk > last)).mappings().all()
            if not rows:
                break
            for row in rows:
                changes = {}
                for field in fields:
                    raw = row[field]
                    if raw is not None:
                        value = int(raw) if field == "days_granted" else raw
                        encoder = ProtectedValue(f"{name}.{field}")
                        changes[field] = encoder.process_bind_param(value, conn.dialect)
                if changes:
                    conn.execute(table.update().where(pk == row[pk.name]).values(**changes))
            last = rows[-1][pk.name]
    op.execute("ALTER TABLE meeting_minutes ENABLE TRIGGER protect_official_source")
    op.execute("ALTER TABLE official_minutes ENABLE TRIGGER protect_evidence")
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS session_version integer NOT NULL DEFAULT 0")
    for model in (AuthAttempt, RevokedSigningKey, MinutesTask):
        model.__table__.create(conn, checkfirst=True)
    op.execute("CREATE OR REPLACE TRIGGER protect_audit BEFORE UPDATE OR DELETE ON audit_events "
               "FOR EACH ROW EXECUTE FUNCTION protect_minutes_evidence()")
    op.execute("CREATE OR REPLACE TRIGGER protect_key_revocation BEFORE UPDATE OR DELETE ON revoked_signing_keys "
               "FOR EACH ROW EXECUTE FUNCTION protect_minutes_evidence()")


def downgrade():
    raise RuntimeError("Restaurar el respaldo coherente de 0012 y sus archivos en un entorno separado")
