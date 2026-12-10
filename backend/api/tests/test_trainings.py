from datetime import datetime, timedelta, timezone

from factories import auth


def payload(participant_ids=None, *, starts_at=None):
    start = starts_at or datetime.now(timezone.utc) + timedelta(days=3)
    return {
        "title": "Capacitación riesgo mecánico",
        "topic": "Prevención de lesiones",
        "instructor": "Equipo SST",
        "starts_at": start.isoformat(),
        "ends_at": (start + timedelta(hours=1)).isoformat(),
        "participant_ids": participant_ids or [],
    }


def test_training_crud_permissions_and_upcoming_reminders(client, tokens):
    created = client.post("/api/v1/capacitaciones", headers=auth(tokens["admin"]), json=payload([2]))
    assert created.status_code == 201
    training_id = created.json()["id"]
    assert created.json()["attendance_open"] is False
    assert (
        client.get(f"/api/v1/capacitaciones/{training_id}", headers=auth(tokens["employee"])).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/capacitaciones/{training_id}",
            headers=auth(tokens["employee"]),
            json={"topic": "Otro tema"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/capacitaciones/{training_id}/cancel", headers=auth(tokens["employee"])
        ).status_code
        == 403
    )

    reminders = client.get("/api/v1/capacitaciones/notificaciones", headers=auth(tokens["employee"])).json()
    assert [row["training_id"] for row in reminders] == [training_id]
    assert client.get("/api/v1/capacitaciones/notificaciones", headers=auth(tokens["other"])).json() == []

    for field in ("starts_at", "topic", "participant_ids"):
        invalid = client.patch(
            f"/api/v1/capacitaciones/{training_id}", headers=auth(tokens["admin"]), json={field: None}
        )
        assert invalid.status_code == 422
    changed = client.patch(
        f"/api/v1/capacitaciones/{training_id}",
        headers=auth(tokens["admin"]),
        json={"topic": "Riesgos y prevención"},
    )
    assert changed.status_code == 200
    assert changed.json()["topic"] == "Riesgos y prevención"
    assert client.get("/api/v1/capacitaciones", headers=auth(tokens["member"])).status_code == 200
    cancelled = client.patch(f"/api/v1/capacitaciones/{training_id}/cancel", headers=auth(tokens["admin"]))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get("/api/v1/capacitaciones/notificaciones", headers=auth(tokens["employee"])).json() == []


def test_attendance_opens_after_training_and_does_not_duplicate(client, tokens):
    start = datetime.now(timezone.utc) - timedelta(hours=3)
    created = client.post(
        "/api/v1/capacitaciones", headers=auth(tokens["admin"]), json=payload([2], starts_at=start)
    )
    assert created.status_code == 201
    training_id = created.json()["id"]
    assert (
        client.post(
            f"/api/v1/capacitaciones/{training_id}/asistencia",
            headers=auth(tokens["employee"]),
            json={"attended": True},
        ).status_code
        == 409
    )
    activated = client.post(
        f"/api/v1/capacitaciones/{training_id}/asistencia/activar", headers=auth(tokens["admin"])
    )
    assert activated.status_code == 200 and activated.json()["attendance_open"] is True
    assert (
        client.post(
            f"/api/v1/capacitaciones/{training_id}/asistencia/activar", headers=auth(tokens["admin"])
        ).status_code
        == 409
    )

    url = f"/api/v1/capacitaciones/{training_id}/asistencia"
    assert client.post(url, headers=auth(tokens["employee"]), json={"attended": True}).status_code == 204
    assert client.post(url, headers=auth(tokens["employee"]), json={"attended": True}).status_code == 204
    roster = client.get(url, headers=auth(tokens["admin"]))
    assert roster.status_code == 200
    assert len(roster.json()) == 1
    assert roster.json()[0]["attended"] is True
    assert client.get(url, headers=auth(tokens["employee"])).status_code == 403
    assert client.get(f"{url}/me", headers=auth(tokens["employee"])).json()["attended"] is True

    corrected = client.put(f"{url}/2", headers=auth(tokens["admin"]), json={"attended": False})
    assert corrected.status_code == 200 and corrected.json()["attended"] is False
    own = client.get(f"{url}/me", headers=auth(tokens["employee"])).json()
    assert own["attended"] is False
    assert own["recorded_at"] is not None
    assert (
        client.get(
            f"/api/v1/capacitaciones/{training_id}/asistencia/me", headers=auth(tokens["other"])
        ).status_code
        == 404
    )


def test_training_rejects_duplicate_or_nonemployee_participants(client, tokens):
    assert (
        client.post("/api/v1/capacitaciones", headers=auth(tokens["admin"]), json=payload()).status_code
        == 422
    )
    assert (
        client.post("/api/v1/capacitaciones", headers=auth(tokens["admin"]), json=payload([2, 2])).status_code
        == 422
    )
    assert (
        client.post("/api/v1/capacitaciones", headers=auth(tokens["admin"]), json=payload([1])).status_code
        == 422
    )
