import base64
import os
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateSchema, DropSchema

# Configure isolated secrets before the application is imported by pytest.
_test_key = tempfile.NamedTemporaryFile()
_test_key.write(base64.b64encode(os.urandom(32)))
_test_key.flush()
os.environ["DATA_KEYRING_FILE"] = _test_key.name

os.environ.setdefault("AUTH_JWT_SECRET", "test-only-secret-value-long-enough-123456789")
os.environ.setdefault("AUTH_DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("UPLOAD_DIR", "/tmp/secure-place-test-uploads")


@pytest.fixture
def test_engine():
    pg_url = os.environ.get("TEST_POSTGRES_URL")
    if pg_url:
        schema = "sgsst_test_" + uuid4().hex
        engine = create_engine(pg_url, connect_args={"options": f"-csearch_path={schema}"})
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))
    else:
        engine = create_engine(
            "sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    try:
        yield engine
    finally:
        if pg_url:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()


@pytest.fixture
def client(test_engine):
    from app.core.database import get_db
    from app.core.security import hash_password
    from app.main import app
    from app.models import Base, User

    engine = test_engine
    if engine.dialect.name == "postgresql":
        cfg = Config()
        cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
    else:
        Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with TestingSession() as db:
        db.add_all(
            [
                User(
                    email="admin@example.org",
                    full_name="Admin User",
                    password_hash=hash_password("AdminPassphrase!42"),
                    role="admin",
                    is_active=True,
                ),
                User(
                    email="employee@example.org",
                    full_name="Employee User",
                    password_hash=hash_password("EmployeePassphrase!42"),
                    role="employee",
                    is_active=True,
                ),
                User(
                    email="other@example.org",
                    full_name="Other User",
                    password_hash=hash_password("OtherPassphrase!42"),
                    role="employee",
                    is_active=True,
                ),
                User(
                    email="member@example.org",
                    full_name="Committee Member",
                    password_hash=hash_password("MemberPassphrase!42"),
                    role="copasst_member",
                    is_active=True,
                ),
            ]
        )
        db.commit()

    def override_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def tokens(client):
    def login(email):
        password = {
            "admin@example.org": "AdminPassphrase!42",
            "employee@example.org": "EmployeePassphrase!42",
            "other@example.org": "OtherPassphrase!42",
            "member@example.org": "MemberPassphrase!42",
        }[email]
        response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        return response.json()["access_token"]

    return {
        "admin": login("admin@example.org"),
        "employee": login("employee@example.org"),
        "other": login("other@example.org"),
        "member": login("member@example.org"),
    }
