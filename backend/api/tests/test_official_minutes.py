"""Phase 7 exercises the real signing protocol, HTTP, storage and database."""

import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from zipfile import ZipFile

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from factories import CONTENT, MEMBER_PASSWORD, auth, create_acta, enrollment, signed
from factories import MEETINGS_API as API
from nacl.signing import SigningKey, VerifyKey
from PIL import Image
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import OfficialMinutes
from app.storage.private_files import read_private

SEC_PASSWORD = "SecretaryPassphrase!42"


@pytest.fixture(autouse=True)
def private_store(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))


def secretary(client, admin):
    credentials = {"email": "secretaria@example.org", "password": SEC_PASSWORD}
    user = client.post(
        "/api/v1/users",
        headers=admin,
        json={
            **credentials,
            "full_name": "Secretaria del comité",
            "role": "secretary",
        },
    )
    assert user.status_code == 201
    return user.json()["id"], auth(client.post("/api/v1/auth/login", json=credentials).json()["access_token"])


def test_preconditions_and_legacy_approval(client, tokens, tmp_path):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    mid, url = create_acta(client, admin, attendees=(), approved=False)
    path = url + "/oficial"
    assert client.post(path + "/preparar", headers=member).status_code == 403
    assert client.post(path + "/preparar", headers=admin).status_code == 409
    assert client.post(path + "/formalizar", headers=admin).status_code == 404
    assert client.patch(url, headers=admin, json={"content": CONTENT}).is_success
    assert client.post(path + "/preparar", headers=admin).status_code == 409
    assert client.post(url + "/aprobar", headers=admin).is_success
    prior = client.get(url, headers=member).json()
    assert client.post(path + "/preparar", headers=admin).status_code == 409
    assert client.get(path, headers=admin).status_code == 404
    assert client.put(f"{API}/{mid}/asistencia/4", headers=admin, json={"attended": True}).is_success
    with (tmp_path / "official-minutes").open("xb"):
        assert client.post(path + "/preparar", headers=admin).status_code == 503
    assert client.get(path, headers=admin).status_code == 404
    assert client.get(url, headers=member).json() == prior


def test_key_enrollment_requires_actor_and_key_possession(client, tokens):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    sid, sec = secretary(client, admin)
    key = SigningKey.generate()
    data = enrollment(key, 4, MEMBER_PASSWORD)
    path = API + "/firmas/claves"
    assert client.post(path, json=data).status_code == 401
    for role in ("employee", "admin"):
        assert client.post(path, headers=auth(tokens[role]), json=data).status_code == 403
    assert client.post(path, headers=member, json={**data, "password": "incorrecta"}).status_code == 403
    assert client.post(path, headers=member, json={**data, "proof": "00" * 64}).status_code == 409
    assert client.post(path, headers=member, json={**data, "user_id": sid}).status_code == 422
    assert client.post(path, headers=member, json=data).status_code == 204
    assert client.post(path, headers=member, json=data).status_code == 204
    assert client.post(path, headers=sec, json=enrollment(key, sid, SEC_PASSWORD)).status_code == 409
    audit = client.get("/api/v1/users/audit-events", headers=admin).json()
    assert sum(r["action"] == "minutes.key_registered" for r in audit) == 1
    assert data["proof"] not in str(audit) and MEMBER_PASSWORD not in str(audit)


def test_all_confirmed_members_sign_and_admin_exports_evidence(client, tokens, test_engine, tmp_path):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    sid, sec = secretary(client, admin)
    mid, base = create_acta(client, admin, attendees=(4, sid))
    path = base + "/oficial"
    prepared = client.post(path + "/preparar", headers=sec).json()
    assert prepared["status"] == "awaiting_signatures" and prepared["missing_signer_ids"] == [4, sid]
    assert prepared["snapshot"]["approved_by"] == 1 and prepared["prepared_by"] == sid
    assert prepared["snapshot"]["content"] == CONTENT and prepared["snapshot"]["approved_revision_id"] is None
    assert client.post(path + "/preparar", headers=admin).json()["version"] == prepared["version"]
    assert client.post(path + "/formalizar", headers=sec).status_code == 409
    assert client.get(path + "/descargar", headers=admin).status_code == 409
    assert client.put(f"{API}/{mid}/asistencia/4", headers=sec, json={"attended": False}).status_code == 409
    assert client.put(f"{API}/{mid}/asistencia/4", headers=sec, json={"attended": True}).is_success
    assert client.patch(base, headers=admin, json={"content": "Reemplazo"}).status_code == 409
    assert client.get(path, headers=auth(tokens["employee"])).status_code == 403
    assert client.get(path).status_code == 401

    keys = {}
    for uid, headers, password in [(4, member, MEMBER_PASSWORD), (sid, sec, SEC_PASSWORD)]:
        key = keys[uid] = SigningKey.generate()
        data = enrollment(key, uid, password)
        message = client.get(path, headers=headers).json()["message_to_sign"]
        payload = signed(key, message)
        assert client.post(path + "/firmas", headers=headers, json=payload).status_code == 403
        assert client.post(API + "/firmas/claves", headers=headers, json=data).status_code == 204
        assert client.post(path + "/firmas", headers=admin, json=payload).status_code == 403
        assert (
            client.post(path + "/firmas", headers=headers, json=signed(key, "otra edición")).status_code
            == 409
        )
        assert client.post(path + "/firmas", headers=headers, json=payload).status_code == 204
        assert client.post(path + "/firmas", headers=headers, json=payload).status_code == 409
        if uid == 4:
            missing = client.post(path + "/formalizar", headers=admin)
            assert missing.json()["detail"]["missing_signer_ids"] == [sid]
            assert client.post(path + "/firmas", headers=sec, json=payload).status_code == 403
    assert client.get(path, headers=sec).json()["status"] == "ready_to_finalize"
    assert client.post(path + "/formalizar", headers=member).status_code == 403
    assert client.get(path + "/descargar", headers=admin).status_code == 409
    done = client.post(path + "/formalizar", headers=sec).json()
    assert done["status"] == "formalized" and done["finalized_by"] == sid
    assert done["missing_signer_ids"] == [] and done["message_to_sign"] is None
    assert client.post(path + "/formalizar", headers=admin).json() == done
    assert client.get(path, headers=member).json() == done
    for headers in (sec, member, auth(tokens["employee"])):
        assert client.get(path + "/descargar?formato=expediente", headers=headers).status_code == 403
    pdf = client.get(path + "/descargar", headers=admin)
    assert pdf.content.startswith(b"%PDF-") and pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["cache-control"] == "private, no-store"
    assert tmp_path.as_posix() not in str(done) and "storage_key" not in done
    package = client.get(path + "/descargar?formato=expediente", headers=admin)
    with ZipFile(BytesIO(package.content)) as archive:
        assert archive.read("acta-1.pdf") == pdf.content
        receipt = json.loads(archive.read("comprobante.json"))
    assert receipt == done
    assert receipt["pdf_sha256"] == prepared["pdf_sha256"] == sha256(pdf.content).hexdigest()
    canonical = json.dumps(
        receipt["snapshot"], sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    assert sha256(canonical).hexdigest() == receipt["snapshot_sha256"]
    for signature in receipt["signatures"]:
        uid = signature["user_id"]
        message = (
            f"Secure Place COPASST/minutes/v1\nversion={done['version']}\nminutes=1\nsigner={uid}\n"
            f"snapshot_sha256={done['snapshot_sha256']}\npdf_sha256={done['pdf_sha256']}\n"
        )
        assert message == signature["signed_message"]
        assert signature["public_key"] == keys[uid].verify_key.encode().hex()
        VerifyKey(bytes.fromhex(signature["public_key"])).verify(
            message.encode(), bytes.fromhex(signature["signature"])
        )
    with Session(test_engine) as db:
        file = tmp_path / db.get(OfficialMinutes, 1).storage_key
        assert (
            read_private(file) == pdf.content
            and file.read_bytes() != pdf.content
            and file.stat().st_mode & 0o777 == 0o400
        )
    audit = client.get("/api/v1/users/audit-events", headers=admin).json()
    for action, count in [
        ("approved", 1),
        ("official_prepared", 1),
        ("signed", 2),
        ("formalized", 1),
        ("official_downloaded", 2),
    ]:
        assert sum(event["action"] == "minutes." + action for event in audit) == count
    assert CONTENT not in str(audit) and receipt["signatures"][0]["signature"] not in str(audit)
    # Corrupt only the deliberately isolated test archive, simulating out-of-band storage damage.
    file.chmod(0o600)
    file.write_bytes(b"test")
    assert client.get(path + "/descargar", headers=admin).status_code == 409
    assert client.get(path, headers=member).status_code == 409
    file.unlink()
    assert client.get(path + "/descargar", headers=admin).status_code == 503


def test_cross_meeting_signatures_and_absent_member(client, tokens):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    sid, sec = secretary(client, admin)
    _, first = create_acta(client, admin)
    _, second = create_acta(client, admin)
    _, third = create_acta(client, admin, attendees=(sid,))
    paths = [x + "/oficial" for x in (first, second, third)]
    for p in paths:
        assert client.post(p + "/preparar", headers=admin).is_success
    key = SigningKey.generate()
    assert client.post(
        API + "/firmas/claves", headers=member, json=enrollment(key, 4, MEMBER_PASSWORD)
    ).is_success
    message = client.get(paths[0], headers=member).json()["message_to_sign"]
    payload = signed(key, message)
    assert client.get(paths[2], headers=member).status_code == 404
    assert client.post(paths[2] + "/firmas", headers=member, json=payload).status_code == 403
    assert client.post(paths[0] + "/firmas", headers=sec, json=payload).status_code == 403
    assert client.post(paths[1] + "/firmas", headers=member, json=payload).status_code == 409
    assert client.post(paths[0] + "/firmas", headers=member, json=payload).status_code == 204
    assert client.post(paths[1] + "/formalizar", headers=admin).status_code == 409
    key2 = SigningKey.generate()
    assert client.post(
        API + "/firmas/claves", headers=sec, json=enrollment(key2, sid, SEC_PASSWORD)
    ).is_success
    msg = client.get(paths[2], headers=sec).json()["message_to_sign"]
    assert client.post(paths[2] + "/firmas", headers=sec, json=signed(key2, msg)).is_success
    assert client.post(paths[2] + "/formalizar", headers=sec).is_success
    assert client.get(paths[2], headers=member).json()["status"] == "formalized"


def test_page_view_uses_archived_pdf_and_committee_visibility(client, tokens, tmp_path):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    sid, sec = secretary(client, admin)
    _, first = create_acta(client, admin)
    _, second = create_acta(client, admin, attendees=(sid,))
    doc = client.post(first + "/oficial/preparar", headers=admin).json()
    assert client.post(second + "/oficial/preparar", headers=admin).is_success
    prefix = first + "/oficial/paginas/"
    assert client.get(prefix + "1").status_code == 401
    assert client.get(prefix + "1", headers=auth(tokens["employee"])).status_code == 403
    assert client.get(second + "/oficial/paginas/1", headers=member).status_code == 404
    page = client.get(prefix + "1", headers=member)
    assert page.status_code == 200 and page.headers["content-type"] == "image/png"
    assert page.headers["cache-control"] == "private, no-store"
    count = int(page.headers["x-page-count"])
    assert count >= 1 and client.get(prefix + str(count), headers=sec).is_success
    assert client.get(prefix + str(count + 1), headers=member).status_code == 404
    assert client.get(prefix + "0", headers=member).status_code == 404
    with Image.open(BytesIO(page.content)) as image:
        assert image.format == "PNG" and image.size == (918, 1188)
    file = tmp_path / "official-minutes" / doc["pdf_sha256"] / "acta-1.pdf"
    file.chmod(0o600)
    file.write_bytes(b"alterado")
    assert client.get(prefix + "1", headers=member).status_code == 409


def test_postgresql_concurrency_and_archival_guards(client, tokens, test_engine):
    if test_engine.dialect.name != "postgresql":
        pytest.skip("Los bloqueos por fila y disparadores requieren PostgreSQL")
    with test_engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
        import_module("migrations.versions.20261209_0012_official_minutes").upgrade()
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    _, base = create_acta(client, admin)
    path = base + "/oficial"
    key = SigningKey.generate()
    assert client.post(
        API + "/firmas/claves", headers=member, json=enrollment(key, 4, MEMBER_PASSWORD)
    ).is_success
    with ThreadPoolExecutor(2) as pool:
        pair = list(pool.map(lambda _: client.post(path + "/preparar", headers=admin), range(2)))
        assert all(r.is_success for r in pair) and pair[0].json()["version"] == pair[1].json()["version"]
        msg = client.get(path, headers=member).json()["message_to_sign"]
        with pytest.raises(DBAPIError), test_engine.begin() as conn:
            conn.execute(text("UPDATE official_minutes SET finalized_at=now(), finalized_by=1"))
        pair = list(
            pool.map(lambda _: client.post(path + "/firmas", headers=member, json=signed(key, msg)), range(2))
        )
        assert sorted(r.status_code for r in pair) == [204, 409]
        pair = list(pool.map(lambda _: client.post(path + "/formalizar", headers=admin), range(2)))
        assert all(r.is_success for r in pair) and pair[0].json() == pair[1].json()
    for stmt in [
        "UPDATE official_minutes SET version='otra'",
        "UPDATE official_minutes SET finalized_at=now()",
        "DELETE FROM official_minutes",
        "UPDATE meeting_minutes SET content='otro'",
        "DELETE FROM minutes_signatures",
        "UPDATE minutes_signatures SET signature='otra'",
        "UPDATE minutes_signing_keys SET user_id=1",
        "DELETE FROM audit_events WHERE action='minutes.formalized'",
    ]:
        with pytest.raises(DBAPIError), test_engine.begin() as conn:
            conn.execute(text(stmt))
    assert client.get(path + "/descargar", headers=admin).is_success
