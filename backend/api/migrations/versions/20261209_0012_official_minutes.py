"""Official COPASST documents, account-bound public keys and detached signatures."""
import sqlalchemy as sa
from alembic import op

revision = "20261209_0012"
down_revision = "20261209_0011"
branch_labels = None
depends_on = None


def upgrade():
    time = sa.DateTime(timezone=True)
    tables = sa.inspect(op.get_bind()).get_table_names()
    if "minutes_signing_keys" not in tables:
        op.create_table("minutes_signing_keys",
                        sa.Column("public_key", sa.String(64), primary_key=True),
                        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
                        sa.Column("registered_at", time, server_default=sa.func.now(), nullable=False))
        op.create_index("ix_minutes_signing_keys_user_id", "minutes_signing_keys", ["user_id"])
    if "official_minutes" not in tables:
        op.create_table("official_minutes",
                        sa.Column("minutes_id", sa.Integer, sa.ForeignKey("meeting_minutes.id"), primary_key=True),
                        sa.Column("version", sa.String(36), unique=True, nullable=False),
                        sa.Column("snapshot", sa.JSON, nullable=False),
                        sa.Column("snapshot_sha256", sa.String(64), nullable=False),
                        sa.Column("pdf_sha256", sa.String(64), nullable=False),
                        sa.Column("storage_key", sa.String(255), unique=True, nullable=False),
                        sa.Column("prepared_by", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
                        sa.Column("prepared_at", time, server_default=sa.func.now(), nullable=False),
                        sa.Column("finalized_by", sa.Integer, sa.ForeignKey("users.id")),
                        sa.Column("finalized_at", time))
    if "minutes_signatures" not in tables:
        op.create_table("minutes_signatures",
                        sa.Column("minutes_id", sa.Integer, sa.ForeignKey("official_minutes.minutes_id"), primary_key=True),
                        sa.Column("signer_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
                        sa.Column("public_key", sa.String(64), sa.ForeignKey("minutes_signing_keys.public_key"), nullable=False),
                        sa.Column("signature", sa.String(128), nullable=False),
                        sa.Column("signed_at", time, server_default=sa.func.now(), nullable=False))
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""
            CREATE OR REPLACE FUNCTION protect_minutes_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF TG_TABLE_NAME = 'official_minutes' AND TG_OP = 'UPDATE' THEN
                    IF OLD.finalized_at IS NULL AND OLD.finalized_by IS NULL
                       AND NEW.finalized_at IS NOT NULL AND NEW.finalized_by IS NOT NULL
                       AND (to_jsonb(OLD) - 'finalized_at' - 'finalized_by') =
                           (to_jsonb(NEW) - 'finalized_at' - 'finalized_by') THEN
                        IF EXISTS (
                            SELECT 1 FROM json_array_elements(OLD.snapshot->'signers') AS member
                            WHERE NOT EXISTS (
                                SELECT 1 FROM minutes_signatures s WHERE s.minutes_id = OLD.minutes_id
                                AND s.signer_id = (member->>'user_id')::integer)
                        ) THEN
                            RAISE EXCEPTION 'Required signatures missing';
                        END IF;
                        RETURN NEW;
                    END IF;
                END IF;
                RAISE EXCEPTION 'Official minutes evidence is immutable';
            END $$;
        """)
        for table in ("minutes_signatures", "minutes_signing_keys", "official_minutes"):
            op.execute(f"CREATE OR REPLACE TRIGGER protect_evidence BEFORE UPDATE OR DELETE ON {table} "
                       "FOR EACH ROW EXECUTE FUNCTION protect_minutes_evidence()")
        op.execute("""
            CREATE OR REPLACE FUNCTION validate_minutes_signer() RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE doc official_minutes%ROWTYPE;
            BEGIN
                SELECT * INTO STRICT doc FROM official_minutes WHERE minutes_id = NEW.minutes_id FOR UPDATE;
                IF doc.finalized_at IS NOT NULL OR NOT EXISTS (
                    SELECT 1 FROM json_array_elements(doc.snapshot->'signers') AS member
                    WHERE (member->>'user_id')::integer = NEW.signer_id
                ) OR NOT EXISTS (
                    SELECT 1 FROM minutes_signing_keys WHERE public_key = NEW.public_key AND user_id = NEW.signer_id
                ) THEN
                    RAISE EXCEPTION 'Invalid signer for official minutes';
                END IF;
                RETURN NEW;
            END $$;
        """)
        op.execute("CREATE OR REPLACE TRIGGER check_signer BEFORE INSERT ON minutes_signatures "
                   "FOR EACH ROW EXECUTE FUNCTION validate_minutes_signer()")
        op.execute("""
            CREATE OR REPLACE FUNCTION protect_official_source() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF EXISTS (SELECT 1 FROM official_minutes WHERE minutes_id = OLD.id) THEN
                    RAISE EXCEPTION 'Archived approval is immutable';
                END IF;
                IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
                RETURN NEW;
            END $$;
        """)
        op.execute("CREATE OR REPLACE TRIGGER protect_official_source BEFORE UPDATE OR DELETE ON meeting_minutes "
                   "FOR EACH ROW EXECUTE FUNCTION protect_official_source()")
        op.execute("""
            CREATE OR REPLACE TRIGGER protect_official_audit BEFORE UPDATE OR DELETE ON audit_events
            FOR EACH ROW WHEN (OLD.action IN ('minutes.approved', 'minutes.key_registered', 'minutes.official_prepared',
                'minutes.signed', 'minutes.formalized', 'minutes.official_downloaded'))
            EXECUTE FUNCTION protect_minutes_evidence()
        """)



def downgrade():
    # Preserve archival evidence, as for previous document migrations.
    pass
