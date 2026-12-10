from datetime import datetime, timedelta, timezone
from io import BytesIO

from factories import auth, make_profile
from PIL import Image


def test_admin_creates_and_reads_profile_without_creating_another_account(client, tokens):
    created = make_profile(client, tokens["admin"])
    assert created.status_code == 201, created.text
    profile = created.json()
    assert profile["id_empleado"] == 2
    assert profile["correo"] == "employee@example.org"
    assert profile["rol"] == "employee"
    assert profile["datos_salud"]["alergias_relevantes"] == "Ninguna"
    assert len(client.get("/api/v1/users", headers=auth(tokens["admin"])).json()) == 4
    assert client.get("/api/v1/employees/2", headers=auth(tokens["admin"])).json() == profile
    directory = client.get("/api/v1/employees", headers=auth(tokens["admin"])).json()
    assert directory == [
        {
            key: profile[key]
            for key in ("id_empleado", "nombres", "apellidos", "correo", "rol", "cedula", "cargo")
        }
    ]
    assert "datos_salud" not in directory[0]
    assert (
        client.post(
            "/api/v1/employees",
            headers=auth(tokens["admin"]),
            json={
                "user_id": 2,
                "nombres": "Duplicado",
                "apellidos": "Perfil",
                "cedula": "CC-2",
                "cargo": "Cargo",
            },
        ).status_code
        == 409
    )


def test_employee_can_only_read_and_edit_own_allergies(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    own = client.get("/api/v1/employees/me", headers=auth(tokens["employee"]))
    assert own.status_code == 200
    assert client.get("/api/v1/employees/me", headers=auth(tokens["other"])).status_code == 404
    updated = client.patch(
        "/api/v1/employees/me",
        headers=auth(tokens["employee"]),
        json={"datos_salud": {"alergias_relevantes": "Polen"}},
    )
    assert updated.status_code == 200
    assert updated.json()["datos_salud"]["alergias_relevantes"] == "Polen"
    assert (
        client.patch(
            "/api/v1/employees/me",
            headers=auth(tokens["employee"]),
            json={"contrato_modalidad": {"modalidad_trabajo": "Remoto"}},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/employees/me",
            headers=auth(tokens["employee"]),
            json={"datos_salud": {"alergias_relevantes": "Polen", "otra_condicion": "dato"}},
        ).status_code
        == 422
    )


def test_admin_updates_profile_and_audit_omits_sensitive_values(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    updated = client.patch(
        "/api/v1/employees/2",
        headers=auth(tokens["admin"]),
        json={"arl_info": {"entidad_arl": "Actualizada"}},
    )
    assert updated.status_code == 200
    assert updated.json()["arl_info"]["entidad_arl"] == "Actualizada"
    events = client.get("/api/v1/users/audit-events", headers=auth(tokens["admin"])).json()
    profile_events = [event for event in events if event["entity_type"] == "employee_profile"]
    assert profile_events
    assert all("Actualizada" not in (event["details"] or "") for event in profile_events)


def test_profile_permissions_and_validation(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    assert client.get("/api/v1/employees", headers=auth(tokens["employee"])).status_code == 403
    assert client.get("/api/v1/employees/2", headers=auth(tokens["member"])).status_code == 403
    assert client.post("/api/v1/employees", headers=auth(tokens["employee"]), json={}).status_code == 403
    assert (
        client.post(
            "/api/v1/employees",
            headers=auth(tokens["admin"]),
            json={"user_id": 99, "nombres": "N", "apellidos": "A", "cedula": "CC-99", "cargo": "Cargo"},
        ).status_code
        == 404
    )
    assert client.patch("/api/v1/employees/2", headers=auth(tokens["admin"]), json={}).status_code == 422


def test_inactive_users_are_hidden_from_employee_directory(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    assert client.patch("/api/v1/users/2/deactivate", headers=auth(tokens["admin"])).status_code == 200
    assert client.get("/api/v1/employees", headers=auth(tokens["admin"])).json() == []
    assert client.get("/api/v1/employees/2", headers=auth(tokens["admin"])).status_code == 200


def test_directory_filters_by_name_cedula_and_cargo(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    for query in ("Empleado Prueba", "CC-001", "Analista SST"):
        response = client.get("/api/v1/employees", headers=auth(tokens["admin"]), params={"q": query})
        assert response.status_code == 200
        assert [row["id_empleado"] for row in response.json()] == [2]
    assert (
        client.get("/api/v1/employees", headers=auth(tokens["admin"]), params={"q": "No existe"}).json() == []
    )


def test_profile_detail_reuses_training_attendance(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    starts = datetime.now(timezone.utc) - timedelta(hours=3)
    training = client.post(
        "/api/v1/capacitaciones",
        headers=auth(tokens["admin"]),
        json={
            "title": "Prevención de caídas",
            "topic": "Trabajo seguro",
            "instructor": "SST",
            "starts_at": starts.isoformat(),
            "ends_at": (starts + timedelta(hours=1)).isoformat(),
            "participant_ids": [2],
        },
    )
    assert training.status_code == 201
    for path, role in (("/api/v1/employees/me", "employee"), ("/api/v1/employees/2", "admin")):
        pending = client.get(path, headers=auth(tokens[role]))
        assert pending.status_code == 200
        assert pending.json()["capacitaciones_registradas"] == []
    assert (
        client.post(
            f"/api/v1/capacitaciones/{training.json()['id']}/asistencia/activar",
            headers=auth(tokens["admin"]),
        ).status_code
        == 200
    )
    attendance = client.post(
        f"/api/v1/capacitaciones/{training.json()['id']}/asistencia",
        headers=auth(tokens["employee"]),
        json={"attended": True},
    )
    assert attendance.status_code == 204
    own = client.get("/api/v1/employees/me", headers=auth(tokens["employee"]))
    recorded = own.json()["capacitaciones_registradas"]
    assert len(recorded) == 1
    assert recorded[0]["id"] == training.json()["id"]
    assert recorded[0]["attended"] is True


def test_profile_photo_is_validated_private_and_removable(client, tokens, monkeypatch):
    from app.core.config import settings

    assert make_profile(client, tokens["admin"]).status_code == 201
    image = BytesIO()
    Image.new("RGB", (4, 4), color="blue").save(image, format="PNG")
    png = image.getvalue()
    upload_url = "/api/v1/employees/me/photo"
    uploaded = client.put(
        upload_url, headers=auth(tokens["employee"]), files={"file": ("avatar.png", png, "image/png")}
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["foto_disponible"] is True
    assert (
        client.get("/api/v1/employees/me", headers=auth(tokens["employee"])).json()["foto_disponible"] is True
    )
    private = client.get("/api/v1/employees/2/photo", headers=auth(tokens["employee"]))
    assert private.status_code == 200
    assert private.headers["content-type"] == "image/png"
    assert client.get("/api/v1/employees/me/photo", headers=auth(tokens["employee"])).status_code == 200
    assert client.get("/api/v1/employees/2/photo", headers=auth(tokens["other"])).status_code == 404
    assert client.get("/api/v1/employees/2/photo", headers=auth(tokens["admin"])).status_code == 200
    assert client.get("/api/v1/employees/2/photo").status_code == 401
    assert (
        client.put(
            "/api/v1/employees/2/photo",
            headers=auth(tokens["admin"]),
            files={"file": ("admin.png", png, "image/png")},
        ).status_code
        == 200
    )
    assert client.delete("/api/v1/employees/2/photo", headers=auth(tokens["admin"])).status_code == 204
    assert client.get("/api/v1/employees/2/photo", headers=auth(tokens["employee"])).status_code == 404
    assert (
        client.put(
            upload_url, headers=auth(tokens["employee"]), files={"file": ("avatar.png", png, "image/png")}
        ).status_code
        == 200
    )
    assert (
        client.put(
            upload_url,
            headers=auth(tokens["employee"]),
            files={"file": ("fake.txt", b"not an image", "image/png")},
        ).status_code
        == 415
    )
    assert (
        client.put(
            upload_url, headers=auth(tokens["employee"]), files={"file": ("fake.txt", png, "text/plain")}
        ).status_code
        == 415
    )
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 10)
    assert (
        client.put(
            upload_url, headers=auth(tokens["employee"]), files={"file": ("large.png", png, "image/png")}
        ).status_code
        == 413
    )
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 10_000_000)
    assert client.delete("/api/v1/employees/me/photo", headers=auth(tokens["employee"])).status_code == 204
    assert client.get("/api/v1/employees/2/photo", headers=auth(tokens["employee"])).status_code == 404


def test_profile_pdf_contains_authorized_six_block_sheet(client, tokens):
    assert make_profile(client, tokens["admin"]).status_code == 201
    own_pdf = client.get("/api/v1/employees/me/pdf", headers=auth(tokens["employee"]))
    assert own_pdf.status_code == 200
    assert own_pdf.headers["content-type"] == "application/pdf"
    assert own_pdf.content.startswith(b"%PDF-")
    assert client.get("/api/v1/employees/2/pdf").status_code == 401
    assert client.get("/api/v1/employees/2/pdf", headers=auth(tokens["other"])).status_code == 404
    assert client.get("/api/v1/employees/2/pdf", headers=auth(tokens["admin"])).content.startswith(b"%PDF-")
    assert client.get("/api/v1/employees/2/pdf", headers=auth(tokens["member"])).status_code == 403
