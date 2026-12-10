"""API tests with real storage. The opt-in inference test calls an actual local llama-server."""

import os
import socket
from contextlib import contextmanager
from pathlib import Path

import pytest
from factories import TEXT, auth
from factories import transcription_meeting_payload as meeting_payload
from sample_files import wav
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.domains.meetings.ai_minutes import AGENDA
from app.main import app
from app.models import MeetingDocumentRevision, MeetingTranscript
from app.storage.private_files import read_private, write_private

API = "/api/v1/reuniones"


def meeting(client, token):
    response = client.post(API, headers=auth(token), json=meeting_payload())
    assert response.status_code == 201
    return response.json()["id"]


def transcript_fixture(client, token, mid):
    audio = client.post(
        f"{API}/{mid}/audio", headers=auth(token), files={"file": ("fixture.wav", wav(), "audio/wav")}
    )
    assert audio.status_code == 201
    recording_id = audio.json()["id"]
    # Start at the 5A review boundary. The transcript file, its index and the approval endpoint are real.
    with contextmanager(app.dependency_overrides[get_db])() as db:
        transcript = db.scalar(
            select(MeetingTranscript).where(MeetingTranscript.recording_id == recording_id)
        )
        target = Path(settings.UPLOAD_DIR) / transcript.storage_key
        target.parent.mkdir(parents=True, exist_ok=True)
        write_private(target, TEXT.encode())
        transcript.status = "in_review"
        db.commit()
        return transcript.id, f"{API}/{mid}/audio/{recording_id}/transcripcion/aprobar"


def test_preconditions_isolation_and_manual_minutes(client, tokens):
    admin = auth(tokens["admin"])
    first, second = meeting(client, tokens["admin"]), meeting(client, tokens["admin"])
    tid, approve = transcript_fixture(client, tokens["admin"], first)
    payload = {"transcript_id": tid}
    url = f"{API}/{first}/resumen/generar"
    assert client.post(url, headers=admin, json=payload).status_code == 409
    assert client.post(approve, headers=admin).status_code == 200
    assert client.post(f"{API}/{second}/resumen/generar", headers=admin, json=payload).status_code == 404
    assert client.get(f"{API}/{second}/documentos/versiones", headers=admin).status_code == 404
    for role in ("employee", "member"):
        headers = auth(tokens[role])
        assert client.post(url, headers=headers, json=payload).status_code == 403
        assert client.post(f"{API}/{first}/acta/generar", headers=headers).status_code == 403
        assert client.get(f"{API}/{first}/resumen", headers=headers).status_code == 403
        assert client.get(f"{API}/{first}/documentos/versiones", headers=headers).status_code == 403
        assert client.post(f"{API}/{first}/resumen/aprobar", headers=headers).status_code == 403
    manual = client.post(
        f"{API}/actas", headers=admin, json={"meeting_id": first, "content": "Contenido manual"}
    )
    assert manual.status_code == 201
    assert client.post(f"{API}/{first}/acta/generar", headers=admin).status_code == 409
    assert (
        client.get(f"{API}/actas/{manual.json()['id']}", headers=admin).json()["content"]
        == "Contenido manual"
    )


@pytest.mark.parametrize("stall,expected", [(False, 503), (True, 504)])
def test_real_transport_failure_leaves_no_document(client, tokens, monkeypatch, stall, expected):
    admin = auth(tokens["admin"])
    mid = meeting(client, tokens["admin"])
    tid, approval = transcript_fixture(client, tokens["admin"], mid)
    assert client.post(approval, headers=admin).is_success
    root = f"{API}/{mid}"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        if stall:
            sock.listen(1)
        monkeypatch.setattr(settings, "LLM_ENDPOINT", f"http://127.0.0.1:{sock.getsockname()[1]}")
        monkeypatch.setattr(settings, "LLM_TIMEOUT_SECONDS", 0.3)
        assert (
            client.post(root + "/resumen/generar", headers=admin, json={"transcript_id": tid}).status_code
            == expected
        )
    assert client.get(root + "/resumen", headers=admin).status_code == 404
    assert client.get(f"{API}/actas", headers=admin).json() == []
    audit = client.get("/api/v1/users/audit-events", headers=admin).json()
    assert any(row["action"] == "summary.generation_failed" for row in audit)
    assert TEXT not in str(audit)


@pytest.mark.skipif(os.environ.get("TEST_LOCAL_LLM") != "1", reason="requires a real local llama-server")
def test_real_local_inference_through_human_approval(client, tokens, monkeypatch, tmp_path):
    admin = auth(tokens["admin"])
    account = {"email": "sec5b@example.org", "password": "SecretaryTestOnly42!"}
    assert (
        client.post(
            "/api/v1/users",
            headers=admin,
            json={
                **account,
                "full_name": "Secretaria de prueba",
                "role": "secretary",
            },
        ).status_code
        == 201
    )
    secretary = auth(client.post("/api/v1/auth/login", json=account).json()["access_token"])
    mid = meeting(client, tokens["admin"])
    root = f"{API}/{mid}"
    other = f"{API}/{meeting(client, tokens['admin'])}"
    tid, approval = transcript_fixture(client, tokens["admin"], mid)
    assert client.post(approval, headers=secretary).is_success
    url = root + "/resumen"
    summary = client.post(url + "/generar", headers=secretary, json={"transcript_id": tid})
    assert summary.status_code == 201, summary.text
    assert summary.json()["status"] == "draft" and summary.json()["approved_at"] is None
    sections = dict(section.split("\n", 1) for section in summary.json()["content"].split("\n\n"))
    assert "El comité aprobó el simulacro." in sections["Decisiones y acuerdos"]
    assert "Ana coordinará la capacitación." in sections["Responsables explícitos"]
    assert client.post(url + "/aprobar", headers=admin).status_code == 409
    assert client.post(root + "/acta/generar", headers=admin).status_code == 409
    reviewed = summary.json()["content"] + "\nPrecisión de la secretaría."
    assert client.patch(url, headers=secretary, json={"content": reviewed, "status": "in_review"}).is_success
    assert client.post(url + "/generar", headers=admin, json={"transcript_id": tid}).status_code == 409
    assert client.post(url + "/aprobar", headers=admin).json()["status"] == "approved"
    assert client.patch(url, headers=secretary, json={"content": "otro"}).status_code == 409
    assert client.get(other + "/resumen", headers=admin).status_code == 404
    assert client.post(other + "/acta/generar", headers=admin).status_code == 404
    # A real inference cut off after one token must never create a row or change the summary.
    with monkeypatch.context() as config:
        config.setattr(settings, "LLM_MAX_TOKENS", 1)
        assert client.post(root + "/acta/generar", headers=secretary).status_code == 502
    assert client.get(f"{API}/actas", headers=admin).json() == []
    assert client.get(url, headers=admin).json()["content"] == reviewed
    draft = client.post(root + "/acta/generar", headers=secretary)
    assert draft.status_code == 201, draft.text
    data = draft.json()
    assert data["status"] == "draft" and data["approved_at"] is None
    assert all(label in data["content"] for label in AGENDA.values())
    assert "Pendiente de completar" in data["content"] and reviewed in data["content"]
    minutes_url = f"{API}/actas/{data['id']}"
    assert client.post(minutes_url + "/aprobar", headers=admin).status_code == 409
    assert client.get(minutes_url, headers=auth(tokens["member"])).status_code == 404
    assert client.patch(minutes_url, headers=admin, json={"content": "Formato perdido"}).status_code == 422
    missing_field = data["content"].replace("Acta N.º:", "Otro:")
    assert client.patch(minutes_url, headers=admin, json={"content": missing_field}).status_code == 422
    edited = data["content"].replace("Acta N.º: Pendiente de completar", "Acta N.º: 005")
    assert client.patch(
        minutes_url, headers=secretary, json={"content": edited, "status": "in_review"}
    ).is_success
    assert client.post(root + "/acta/generar", headers=admin).status_code == 409
    assert client.post(minutes_url + "/aprobar", headers=auth(tokens["member"])).status_code == 403
    # Filesystem failure rolls the human approval back and leaves it retryable.
    (tmp_path / "minutes").write_text("test", encoding="utf-8")
    with monkeypatch.context() as config:
        config.setattr(settings, "UPLOAD_DIR", str(tmp_path))
        assert client.post(minutes_url + "/aprobar", headers=admin).status_code == 503
    assert client.get(minutes_url, headers=admin).json()["status"] == "in_review"
    assert client.post(minutes_url + "/aprobar", headers=admin).json()["approved_at"]
    assert client.get(minutes_url, headers=auth(tokens["member"])).json()["content"] == edited
    assert client.get(minutes_url, headers=auth(tokens["employee"])).status_code == 404
    history = client.get(root + "/documentos/versiones", headers=secretary).json()
    assert [v["action"] for v in history] == ["generated", "updated", "approved"] * 2
    assert [v["content"] for v in history] == [
        summary.json()["content"],
        reviewed,
        reviewed,
        data["content"],
        edited,
        edited,
    ]
    assert "storage_key" not in history[-1]
    with contextmanager(app.dependency_overrides[get_db])() as db:
        archived = db.get(MeetingDocumentRevision, history[-1]["id"]).storage_key
        file = Path(settings.UPLOAD_DIR) / archived
        assert file.name == Path(db.get(MeetingTranscript, tid).storage_key).name
        assert read_private(file).decode() == edited and edited.encode() not in file.read_bytes()
        assert file.stat().st_mode & 0o777 == 0o600
    assert history[0]["model"] == history[3]["model"] == settings.LLM_MODEL
    audit = client.get("/api/v1/users/audit-events", headers=admin).json()
    assert TEXT.split(".")[0] not in str(audit) and "Precisión de la secretaría" not in str(audit)
    assert client.put(root + "/asistencia/4", headers=admin, json={"attended": True}).is_success
    original = file.read_bytes()
    file.write_bytes(b"contenido no aprobado")
    assert client.post(minutes_url + "/oficial/preparar", headers=admin).status_code == 409
    file.write_bytes(original)
    official = client.post(minutes_url + "/oficial/preparar", headers=secretary)
    assert official.status_code == 200, official.text
    snapshot = official.json()["snapshot"]
    assert snapshot["approved_revision_id"] == history[-1]["id"]
    assert snapshot["content"] == edited and official.json()["missing_signer_ids"] == [4]
    private_pdf = (
        Path(settings.UPLOAD_DIR)
        / "official-minutes"
        / official.json()["pdf_sha256"]
        / file.with_suffix(".pdf").name
    )
    assert read_private(private_pdf).startswith(b"%PDF-") and file.read_bytes() == original
