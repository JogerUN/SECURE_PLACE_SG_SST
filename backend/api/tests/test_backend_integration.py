import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from factories import (
    MEMBER_PASSWORD,
    TEXT,
    auth,
    create_acta,
    enrollment,
    make_profile,
    meeting_payload,
    report_payload,
    signed,
)
from nacl.signing import SigningKey
from sample_files import pdf, wav
from sqlalchemy import text

from app.core.config import settings
from app.core.protection import MAGIC, ProtectionError
from app.storage.private_files import read_private, write_private

API = "/api/v1"
MEET = API + "/reuniones"


def test_encrypted_fields_and_authenticated_files(client, tokens, test_engine, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    assert make_profile(client, tokens["admin"]).is_success
    with test_engine.connect() as conn:
        row = conn.execute(
            text("select cedula, datos_salud, datos_psicosociales from employee_profiles")
        ).one()
        assert all(word not in str(row) for word in ("CC-001234", "alergias", "nivel_intralaboral"))
    first, second = tmp_path / "uno", tmp_path / "dos"
    write_private(first, b"reservado")
    write_private(second, b"reservado")
    assert first.read_bytes().startswith(MAGIC) and first.read_bytes() != second.read_bytes()
    first.write_bytes(second.read_bytes())
    with pytest.raises(ProtectionError):
        read_private(first)
    first.write_bytes(b"reservado")
    with pytest.raises(ProtectionError):
        read_private(first)


def test_password_throttle_session_and_private_errors(client, tokens, monkeypatch):
    url = API + "/auth/login"
    bad = {"email": "employee@example.org", "password": "IncorrectaConfidencial"}
    monkeypatch.setattr(settings, "LOGIN_ACCOUNT_LIMIT", 2)
    for _ in range(2):
        assert client.post(url, json=bad).status_code == 401
    assert client.post(url, json=bad, headers={"X-Forwarded-For": "unused"}).status_code == 429
    old = auth(tokens["other"])
    change = {"current_password": "OtherPassphrase!42", "new_password": "NuevaPassphrase!47"}
    assert client.put(API + "/auth/password", headers=old, json=change).status_code == 204
    assert client.get(API + "/users/me", headers=old).status_code == 401
    assert client.post(
        url, json={"email": "other@example.org", "password": change["new_password"]}
    ).is_success
    invalid = client.put(
        API + "/auth/password",
        headers=auth(tokens["admin"]),
        json={"current_password": "reservado", "new_password": "privado"},
    )
    assert invalid.status_code == 422 and "privado" not in invalid.text
    assert invalid.headers["cache-control"] == "private, no-store"


def test_postgresql_parallel_login_budget(client, tokens, test_engine, monkeypatch):
    if test_engine.dialect.name != "postgresql":
        pytest.skip("Presupuesto compartido concurrente en PostgreSQL")
    monkeypatch.setattr(settings, "LOGIN_ACCOUNT_LIMIT", 2)

    def attempt(_):
        return client.post(
            API + "/auth/login", json={"email": "nadie@example.org", "password": "incorrecta"}
        ).status_code

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(attempt, range(4))) == [401, 401, 429, 429]


def test_multipart_reports_month_and_immutable_evidence(client, tokens, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    employee, admin = auth(tokens["employee"]), auth(tokens["admin"])
    root = API + "/autorreportes"
    payload = {**report_payload("sick_leave"), "occurred_at": "2026-12-01T04:59:59Z"}
    invalid = client.post(
        root,
        headers=employee,
        data=payload,
        files={"file": ("m.pdf", b"%PDF-1.4 incomplete", "application/pdf")},
    )
    assert invalid.status_code == 415 and client.get(root, headers=admin).json() == []
    blob = pdf()
    result = client.post(
        root, headers=employee, data=payload, files={"file": ("m.pdf", blob, "application/pdf")}
    )
    assert result.status_code == 201, result.text
    item = root + "/" + str(result.json()["id"])
    assert list(tmp_path.iterdir())[0].read_bytes().startswith(MAGIC)
    assert client.get(item + "/evidence", headers=employee).content == blob
    assert client.patch(
        item + "/decision", headers=admin, json={"status": "approved", "reason": "Soporte verificado"}
    ).is_success
    assert (
        client.post(
            item + "/evidence", headers=employee, files={"file": ("m.pdf", blob, "application/pdf")}
        ).status_code
        == 409
    )
    monthly = API + "/dashboard/informe-mensual?year=2026&month="
    before = client.get(monthly + "11", headers=admin).json()
    assert (
        before["granted_days_for_leaves_starting_in_month"] == 4
        and before["employees_with_approved_leave"] == 1
    )
    assert client.get(monthly + "12", headers=admin).json()["approved_sick_leaves"] == 0
    assert client.get(monthly + "11", headers=employee).status_code == 403
    assert payload["description"] not in str(before)


def test_confirmation_is_private_and_separate_from_attendance(client, tokens, test_engine):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    assert make_profile(client, tokens["admin"], 4).is_success
    meeting = client.post(
        MEET, headers=admin, json={**meeting_payload(), "requires_confirmation": True}
    ).json()
    url = f"{MEET}/{meeting['id']}"
    data = {"will_attend": False, "reason": "incapacidad"}
    assert client.put(url + "/confirmacion", headers=auth(tokens["employee"]), json=data).status_code == 404
    assert client.put(url + "/confirmacion", headers=member, json={"will_attend": False}).status_code == 422
    answer = client.put(url + "/confirmacion", headers=member, json=data)
    assert answer.json()["cedula"] == "CC-001234"
    assert client.get(url + "/confirmaciones", headers=member).status_code == 403
    assert client.get(url + "/confirmaciones", headers=admin).json() == [answer.json()]
    assert client.get(url, headers=admin).json()["attendees"][0]["attended"] is None
    with test_engine.connect() as conn:
        raw = conn.scalar(text("select confirmation from meeting_attendance"))
        assert "incapacidad" not in raw and "001234" not in raw


def test_withdraw_audio_draft_and_follow_approved_commitment(client, tokens):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    mid, url = create_acta(client, admin, approved=False)
    assert client.delete(url, headers=member).status_code == 403
    assert client.delete(url, headers=admin).status_code == 204
    assert client.get(url, headers=admin).status_code == 404
    content = "Desarrollo de la agenda del comité\n6. Compromisos y tareas\nRevisar señalización.\n7. Definición fecha próxima reunión"
    replacement = client.post(MEET + "/actas", headers=admin, json={"meeting_id": mid, "content": content})
    assert replacement.status_code == 201
    url = MEET + "/actas/" + str(replacement.json()["id"])
    assert client.get(url + "/tareas", headers=member).status_code == 404
    (task,) = client.get(url + "/tareas", headers=admin).json()
    assert task["description"] == "Revisar señalización."
    assert client.patch(url, headers=admin, json={"content": content}).is_success
    assert client.post(url + "/aprobar", headers=admin).is_success
    (task,) = client.get(url + "/tareas", headers=member).json()
    assert client.patch(url + f"/tareas/{task['id']}", headers=admin, json={"completed": True}).json()[
        "completed"
    ]
    assert client.delete(url, headers=admin).status_code == 409
    audio = client.post(
        f"{MEET}/{mid}/audio", headers=admin, files={"file": ("x.wav", wav(), "audio/wav")}
    ).json()["id"]
    audio_url = f"{MEET}/{mid}/audio/{audio}"
    assert client.delete(audio_url, headers=admin).status_code == 204
    assert client.get(audio_url, headers=admin).status_code == 404
    assert client.post(audio_url + "/transcribir", headers=admin).status_code == 404


def test_revoked_signing_key_keeps_historical_evidence(client, tokens):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    _, first = create_acta(client, admin)
    _, second = create_acta(client, admin)
    key = SigningKey.generate()
    data = enrollment(key, 4, MEMBER_PASSWORD)
    assert client.post(MEET + "/firmas/claves", headers=member, json=data).is_success
    for url in (first, second):
        assert client.post(url + "/oficial/preparar", headers=admin).is_success
    msg = client.get(first + "/oficial", headers=member).json()["message_to_sign"]
    assert client.post(first + "/oficial/firmas", headers=member, json=signed(key, msg)).is_success
    assert client.post(first + "/oficial/formalizar", headers=admin).is_success
    revoke = {k: data[k] for k in ("password", "public_key")}
    assert client.post(MEET + "/firmas/claves/revocar", headers=member, json=revoke).status_code == 204
    msg = client.get(second + "/oficial", headers=member).json()["message_to_sign"]
    assert client.post(second + "/oficial/firmas", headers=member, json=signed(key, msg)).status_code == 403
    assert client.get(first + "/oficial/descargar", headers=admin).content.startswith(b"%PDF")


@pytest.mark.skipif(
    not os.getenv("TEST_STT_AUDIO") or os.getenv("TEST_LOCAL_LLM") != "1",
    reason="Requiere voz y ambos motores locales",
)
def test_local_audio_through_official_archive(client, tokens):
    admin, member = auth(tokens["admin"]), auth(tokens["member"])
    mid = client.post(MEET, headers=admin, json=meeting_payload()).json()["id"]
    root = f"{MEET}/{mid}"
    assert client.put(root + "/asistencia/4", headers=admin, json={"attended": True}).is_success
    rec = client.post(
        root + "/audio",
        headers=admin,
        files={"file": ("reunion.wav", Path(os.environ["TEST_STT_AUDIO"]).read_bytes(), "audio/wav")},
    ).json()["id"]
    audio = root + f"/audio/{rec}"
    transcribed = client.post(audio + "/transcribir", headers=admin)
    assert transcribed.is_success and len(transcribed.json()["content"].split()) > 2, transcribed.text
    transcript = audio + "/transcripcion"
    assert client.patch(transcript, headers=admin, json={"content": TEXT}).is_success
    assert client.post(transcript + "/aprobar", headers=admin).is_success
    summary = client.post(
        root + "/resumen/generar", headers=admin, json={"transcript_id": transcribed.json()["id"]}
    )
    assert summary.is_success, summary.text
    assert client.patch(
        root + "/resumen", headers=admin, json={"content": summary.json()["content"], "status": "in_review"}
    ).is_success
    assert client.post(root + "/resumen/aprobar", headers=admin).is_success
    acta = client.post(root + "/acta/generar", headers=admin)
    assert acta.is_success, acta.text
    url = MEET + f"/actas/{acta.json()['id']}"
    assert client.patch(url, headers=admin, json={"content": acta.json()["content"]}).is_success
    assert client.post(url + "/aprobar", headers=admin).is_success
    assert client.post(url + "/oficial/preparar", headers=admin).is_success
    key = SigningKey.generate()
    assert client.post(
        MEET + "/firmas/claves", headers=member, json=enrollment(key, 4, MEMBER_PASSWORD)
    ).is_success
    msg = client.get(url + "/oficial", headers=member).json()["message_to_sign"]
    assert client.post(url + "/oficial/firmas", headers=member, json=signed(key, msg)).is_success
    assert client.post(url + "/oficial/formalizar", headers=admin).is_success
    assert client.get(url + "/oficial/descargar?formato=expediente", headers=admin).content.startswith(b"PK")


def test_origin_budget_and_expiry_are_shared_across_accounts(client, test_engine, monkeypatch):
    monkeypatch.setattr(settings, "LOGIN_SOURCE_LIMIT", 2)
    for n, status in enumerate((401, 401, 429)):
        response = client.post(
            API + "/auth/login", json={"email": f"absent{n}@example.org", "password": "incorrecta"}
        )
        assert response.status_code == status
    with test_engine.begin() as conn:
        assert all("example" not in key for key in conn.scalars(text("select bucket from auth_attempts")))
        conn.execute(text("update auth_attempts set expires=0"))
    assert client.post(
        API + "/auth/login", json={"email": "admin@example.org", "password": "AdminPassphrase!42"}
    ).is_success


def test_missing_key_and_symlinks_fail_closed(client, tmp_path, monkeypatch):
    from app.core.protection import load_keyring
    from app.storage.private_files import private_path

    root = tmp_path / "store"
    root.mkdir()
    (root / "link").symlink_to(tmp_path)
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(root))
    with pytest.raises(OSError):
        private_path("link/otro")
    with monkeypatch.context() as override:
        override.setattr(settings, "DATA_KEYRING_FILE", str(tmp_path / "missing"))
        load_keyring.cache_clear()
        with pytest.raises(ProtectionError):
            write_private(root / "private", b"reservado")
        assert not (root / "private").exists()
    load_keyring.cache_clear()


def test_suggestions_and_signature_requests_follow_roster(client, tokens, test_engine):
    admin, member, other = (auth(tokens[role]) for role in ("admin", "member", "other"))
    mid, url = create_acta(client, admin, approved=False)
    suggestion = f"{MEET}/{mid}/acta/sugerencias"
    content = "Corregir el punto de señalización"
    assert client.post(suggestion, headers=other, json={"content": content}).status_code == 403
    assert client.post(suggestion, headers=member, json={"content": content}).status_code == 204
    assert client.get(url, headers=member).status_code == 404
    assert client.get(url + "/sugerencias", headers=member).status_code == 403
    assert client.get(url + "/sugerencias", headers=admin).json()[0]["content"] == content
    with test_engine.connect() as connection:
        assert content not in connection.scalar(text("select content from minutes_suggestions"))
    assert content not in client.get(url, headers=admin).json()["content"]
    assert client.patch(url, headers=admin, json={"content": "Texto revisado en comité"}).is_success
    assert client.post(url + "/aprobar", headers=admin).is_success
    assert client.post(suggestion, headers=member, json={"content": content}).status_code == 409
    for _ in range(2):
        assert client.post(url + "/oficial/preparar", headers=admin).is_success
    inbox = API + "/notificaciones"
    notices = [
        n for n in client.get(inbox, headers=member).json()["items"] if n["kind"] == "signature_requested"
    ]
    (notice,) = notices
    assert notice["entity_id"] == int(url.rsplit("/", 1)[1])
    read_url = f"{inbox}/meeting/{notice['id']}/leida"
    assert client.put(read_url, headers=other).status_code == 404
    assert client.put(read_url, headers=member).status_code == 204
