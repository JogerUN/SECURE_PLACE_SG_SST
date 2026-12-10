from datetime import datetime, timedelta, timezone

from factories import auth
from sample_files import pdf, wav


def test_json_login_and_no_public_registration(client):
    response = client.post(
        "/api/v1/auth/login", json={"email": "admin@example.org", "password": "AdminPassphrase!42"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert client.post("/api/v1/auth/register", json={}).status_code == 404


def test_rbac_user_creation_and_session_revocation(client, tokens):
    assert client.get("/api/v1/users", headers=auth(tokens["employee"])).status_code == 403
    created = client.post(
        "/api/v1/users",
        headers=auth(tokens["admin"]),
        json={
            "email": "new@example.org",
            "password": "LongEnoughPassphrase#1",
            "full_name": "New Person",
            "role": "employee",
        },
    )
    assert created.status_code == 201
    assert "password_hash" not in created.json()
    assert (
        client.post(
            "/api/v1/users",
            headers=auth(tokens["admin"]),
            json={
                "email": "bad@example.org",
                "password": "LongEnoughPassphrase#1",
                "full_name": "Bad Role",
                "role": "superuser",
            },
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/v1/users/2", headers=auth(tokens["admin"]), json={"role": "copasst_member"}
        ).json()["role"]
        == "copasst_member"
    )
    assert (
        client.patch("/api/v1/users/2", headers=auth(tokens["admin"]), json={"full_name": None}).status_code
        == 422
    )
    assert client.get("/api/v1/users/audit-events", headers=auth(tokens["admin"])).status_code == 200
    assert client.get("/api/v1/users/me", headers=auth(tokens["employee"])).status_code == 401
    token = client.post(
        "/api/v1/auth/login", json={"email": "employee@example.org", "password": "EmployeePassphrase!42"}
    ).json()["access_token"]
    assert client.delete("/api/v1/auth/session", headers=auth(token)).status_code == 204
    assert client.get("/api/v1/users/me", headers=auth(token)).status_code == 401
    assert client.get("/api/v1/users/me", headers=auth(tokens["employee"])).status_code == 401


def test_meeting_minutes_review_and_employee_visibility(client, tokens):
    start = datetime.now(timezone.utc) + timedelta(days=2)
    meeting = client.post(
        "/api/v1/reuniones",
        headers=auth(tokens["admin"]),
        json={
            "title": "Ordinaria",
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
            "topic": "Plan anual",
            "agenda": "Revisión de tareas",
            "location": "Bogotá",
        },
    )
    assert meeting.status_code == 201
    minutes = client.post(
        "/api/v1/reuniones/actas",
        headers=auth(tokens["admin"]),
        json={"meeting_id": meeting.json()["id"], "content": "Borrador de acta"},
    )
    assert minutes.status_code == 201
    assert client.get("/api/v1/reuniones/actas", headers=auth(tokens["employee"])).json() == []
    assert client.get("/api/v1/reuniones/actas", headers=auth(tokens["member"])).json() == []
    reviewed = client.patch(
        f"/api/v1/reuniones/actas/{minutes.json()['id']}",
        headers=auth(tokens["admin"]),
        json={"content": "Acta revisada", "status": "in_review"},
    )
    assert reviewed.status_code == 200
    approved = client.post(
        f"/api/v1/reuniones/actas/{minutes.json()['id']}/aprobar", headers=auth(tokens["admin"])
    )
    assert approved.status_code == 200
    assert (
        client.get("/api/v1/reuniones/actas", headers=auth(tokens["member"])).json()[0]["status"]
        == "approved"
    )
    assert (
        client.get(
            f"/api/v1/reuniones/actas/{minutes.json()['id']}", headers=auth(tokens["employee"])
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/reuniones/actas/{minutes.json()['id']}",
            headers=auth(tokens["admin"]),
            json={"content": "Changed", "status": "draft"},
        ).status_code
        == 409
    )


def test_training_and_report_isolation_and_reasoned_decision(client, tokens):
    start = datetime.now(timezone.utc) - timedelta(hours=3)
    training = client.post(
        "/api/v1/capacitaciones",
        headers=auth(tokens["admin"]),
        json={
            "title": "Riesgo mecánico",
            "topic": "Prevención",
            "instructor": "SST",
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
            "participant_ids": [2],
        },
    )
    assert training.status_code == 201
    assert (
        client.post(
            f"/api/v1/capacitaciones/{training.json()['id']}/asistencia/activar",
            headers=auth(tokens["admin"]),
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/capacitaciones/{training.json()['id']}/asistencia",
            headers=auth(tokens["employee"]),
            json={"attended": True},
        ).status_code
        == 204
    )
    assert client.post("/api/v1/capacitaciones", headers=auth(tokens["employee"]), json={}).status_code == 403
    report = client.post(
        "/api/v1/autorreportes",
        headers=auth(tokens["employee"]),
        json={
            "report_type": "risk",
            "classification": "Condición insegura",
            "location": "Bodega",
            "occurred_at": start.isoformat(),
            "description": "Estantería sin anclaje y con riesgo de caída",
        },
    )
    assert report.status_code == 201
    report_id = report.json()["id"]
    assert len(client.get("/api/v1/autorreportes", headers=auth(tokens["employee"])).json()) == 1
    assert client.get("/api/v1/autorreportes", headers=auth(tokens["other"])).json() == []
    assert (
        client.patch(
            f"/api/v1/autorreportes/{report_id}/decision",
            headers=auth(tokens["employee"]),
            json={"status": "rejected", "reason": "No"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/autorreportes/{report_id}/decision",
            headers=auth(tokens["admin"]),
            json={"status": "rejected", "reason": "Revisado y rechazado con sustento"},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/dashboard/metricas", headers=auth(tokens["employee"])).status_code == 403


def test_medical_evidence_download_is_owner_or_admin_only(client, tokens):
    start = datetime.now(timezone.utc)
    created = client.post(
        "/api/v1/autorreportes",
        headers=auth(tokens["employee"]),
        json={
            "report_type": "sick_leave",
            "classification": "Incapacidad",
            "location": "Privado",
            "occurred_at": start.isoformat(),
            "description": "Soporte de incapacidad de prueba",
            "days_granted": 3,
        },
    )
    report_id = created.json()["id"]
    assert (
        client.patch(
            f"/api/v1/autorreportes/{report_id}/decision",
            headers=auth(tokens["admin"]),
            json={"status": "approved", "reason": "Soporte revisado"},
        ).status_code
        == 409
    )
    wrong_type = client.post(
        f"/api/v1/autorreportes/{report_id}/evidence",
        headers=auth(tokens["employee"]),
        files={"file": ("fake.pdf", b"not a PDF", "application/pdf")},
    )
    assert wrong_type.status_code == 415
    wrong_incapacity_format = client.post(
        f"/api/v1/autorreportes/{report_id}/evidence",
        headers=auth(tokens["employee"]),
        files={"file": ("certificate.jpg", b"\xff\xd8\xffimage", "image/jpeg")},
    )
    assert wrong_incapacity_format.status_code == 415
    upload = client.post(
        f"/api/v1/autorreportes/{report_id}/evidence",
        headers=auth(tokens["employee"]),
        files={"file": ("certificate.pdf", pdf(), "application/pdf")},
    )
    assert upload.status_code == 201
    assert (
        client.get(
            f"/api/v1/autorreportes/{report_id}/evidence", headers=auth(tokens["employee"])
        ).status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/autorreportes/{report_id}/evidence", headers=auth(tokens["other"])).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/autorreportes/{report_id}/evidence", headers=auth(tokens["admin"])).status_code
        == 200
    )
    approved = client.patch(
        f"/api/v1/autorreportes/{report_id}/decision",
        headers=auth(tokens["admin"]),
        json={"status": "approved", "reason": "Certificado EPS revisado"},
    )
    assert approved.status_code == 200
    assert approved.json()["days_granted"] == 3


def test_audio_is_private_and_file_type_checked(client, tokens):
    start = datetime.now(timezone.utc) + timedelta(days=2)
    meeting = client.post(
        "/api/v1/reuniones",
        headers=auth(tokens["admin"]),
        json={
            "title": "Sesión",
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
            "topic": "Seguimiento",
            "agenda": "Puntos",
            "location": "Bogotá",
        },
    ).json()
    url = f"/api/v1/reuniones/{meeting['id']}/audio"
    denied = client.post(
        url, headers=auth(tokens["employee"]), files={"file": ("audio.mp3", b"ID3 sample", "audio/mpeg")}
    )
    assert denied.status_code == 403
    invalid = client.post(
        url, headers=auth(tokens["admin"]), files={"file": ("audio.mp3", b"text instead", "audio/mpeg")}
    )
    assert invalid.status_code == 415
    uploaded = client.post(
        url, headers=auth(tokens["admin"]), files={"file": ("audio.wav", wav(), "audio/wav")}
    )
    assert uploaded.status_code == 201
    assert client.get(url, headers=auth(tokens["admin"])).json()[0]["id"] == uploaded.json()["id"]
    assert client.get(f"{url}/{uploaded.json()['id']}", headers=auth(tokens["admin"])).status_code == 200
