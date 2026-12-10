from datetime import datetime, timedelta, timezone

from factories import auth, meeting_payload


def test_convocation_snapshots_members_and_persists_private_notifications(client, tokens):
    created = client.post(
        "/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload("extraordinary")
    )
    assert created.status_code == 201, created.text
    meeting_id = created.json()["id"]
    assert created.json()["meeting_type"] == "extraordinary"
    assert created.json()["modality"] == "virtual"
    assert created.json()["location"].startswith("https://")

    assert client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["employee"])).status_code == 404
    detail = client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["member"]))
    assert detail.status_code == 200
    assert [row["attendee_id"] for row in detail.json()["attendees"]] == [4]
    assert detail.json()["attendees"][0]["attended"] is None
    assert detail.json()["quorum"] == {
        "member_count": 1,
        "recorded_count": 0,
        "present_count": 0,
        "required_count": 1,
        "verified": False,
        "verification_phase": "before_30_minutes",
        "checked_at": detail.json()["quorum"]["checked_at"],
    }

    member_notifications = client.get(
        "/api/v1/reuniones/notificaciones", headers=auth(tokens["member"])
    ).json()
    assert len(member_notifications) == 1
    assert member_notifications[0]["meeting_id"] == meeting_id
    assert "Nueva convocatoria" in member_notifications[0]["title"]
    assert client.get("/api/v1/reuniones/notificaciones", headers=auth(tokens["admin"])).json() == []


def test_meeting_edit_attendance_quorum_counts_and_cancellation(client, tokens):
    created = client.post("/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload())
    meeting_id = created.json()["id"]
    changed_start = datetime.now(timezone.utc) + timedelta(days=7)
    updated = client.patch(
        f"/api/v1/reuniones/{meeting_id}",
        headers=auth(tokens["member"]),
        json={"starts_at": changed_start.isoformat(), "agenda": "Orden del día actualizado"},
    )
    assert updated.status_code == 403
    updated = client.patch(
        f"/api/v1/reuniones/{meeting_id}",
        headers=auth(tokens["admin"]),
        json={
            "starts_at": changed_start.isoformat(),
            "ends_at": (changed_start + timedelta(hours=1)).isoformat(),
            "agenda": "Orden del día actualizado",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["agenda"] == "Orden del día actualizado"
    assert (
        client.patch(
            f"/api/v1/reuniones/{meeting_id}",
            headers=auth(tokens["admin"]),
            json={"ends_at": changed_start.isoformat()},
        ).status_code
        == 422
    )

    assert (
        client.put(
            f"/api/v1/reuniones/{meeting_id}/asistencia/2",
            headers=auth(tokens["admin"]),
            json={"attended": True},
        ).status_code
        == 404
    )
    recorded = client.put(
        f"/api/v1/reuniones/{meeting_id}/asistencia/4", headers=auth(tokens["admin"]), json={"attended": True}
    )
    assert recorded.status_code == 200
    detail = client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["member"])).json()
    assert detail["quorum"]["present_count"] == 1
    assert detail["quorum"]["recorded_count"] == 1

    notifications = client.get("/api/v1/reuniones/notificaciones", headers=auth(tokens["member"])).json()
    assert len(notifications) == 2
    assert notifications[0]["title"] == "Convocatoria actualizada"
    cancelled = client.patch(f"/api/v1/reuniones/{meeting_id}/cancel", headers=auth(tokens["admin"]))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert (
        client.patch(
            f"/api/v1/reuniones/{meeting_id}",
            headers=auth(tokens["admin"]),
            json={"agenda": "No se edita cancelada"},
        ).status_code
        == 409
    )
    assert (
        client.patch(f"/api/v1/reuniones/{meeting_id}/cancel", headers=auth(tokens["admin"])).status_code
        == 409
    )
    notifications = client.get("/api/v1/reuniones/notificaciones", headers=auth(tokens["member"])).json()
    assert len(notifications) == 3
    assert notifications[0]["title"] == "Reunión cancelada"


def test_meeting_status_and_input_validation(client, tokens):
    assert (
        client.post(
            "/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload("invalid")
        ).status_code
        == 422
    )
    bad_interval = meeting_payload()
    bad_interval["ends_at"] = bad_interval["starts_at"]
    assert (
        client.post("/api/v1/reuniones", headers=auth(tokens["admin"]), json=bad_interval).status_code == 422
    )
    created = client.post("/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload())
    meeting_id = created.json()["id"]
    held = client.patch(
        f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["admin"]), json={"status": "held"}
    )
    assert held.status_code == 200
    assert held.json()["status"] == "held"


def test_secretary_can_manage_convocation_and_receives_own_notice(client, tokens):
    created_user = client.post(
        "/api/v1/users",
        headers=auth(tokens["admin"]),
        json={
            "email": "secretary@example.org",
            "password": "SecretaryPassphrase#42",
            "full_name": "COPASST Secretary",
            "role": "secretary",
        },
    )
    assert created_user.status_code == 201
    login = client.post(
        "/api/v1/auth/login", json={"email": "secretary@example.org", "password": "SecretaryPassphrase#42"}
    )
    secretary = login.json()["access_token"]
    created = client.post("/api/v1/reuniones", headers=auth(secretary), json=meeting_payload())
    assert created.status_code == 201
    meeting_id = created.json()["id"]
    detail = client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(secretary)).json()
    assert created_user.json()["id"] in [row["attendee_id"] for row in detail["attendees"]]
    notification = client.get("/api/v1/reuniones/notificaciones", headers=auth(secretary)).json()
    assert len(notification) == 1
    assert notification[0]["meeting_id"] == meeting_id
    assert (
        client.put(
            f"/api/v1/reuniones/{meeting_id}/asistencia/{created_user.json()['id']}",
            headers=auth(secretary),
            json={"attended": True},
        ).status_code
        == 200
    )


def test_quorum_verification_snapshots_only_committee_and_audits_phase(client, tokens):
    secretary_user = client.post(
        "/api/v1/users",
        headers=auth(tokens["admin"]),
        json={
            "email": "quorum.secretary@example.org",
            "password": "SecretaryPassphrase#42",
            "full_name": "COPASST Secretary",
            "role": "secretary",
        },
    )
    assert secretary_user.status_code == 201
    secretary_token = client.post(
        "/api/v1/auth/login",
        json={
            "email": "quorum.secretary@example.org",
            "password": "SecretaryPassphrase#42",
        },
    ).json()["access_token"]

    created = client.post("/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload())
    assert created.status_code == 201
    meeting_id = created.json()["id"]
    assert client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["employee"])).status_code == 404
    detail = client.get(f"/api/v1/reuniones/{meeting_id}", headers=auth(tokens["member"])).json()
    invitees = {row["attendee_id"] for row in detail["attendees"]}
    assert invitees == {4, secretary_user.json()["id"]}
    assert 1 not in invitees  # admin
    assert 2 not in invitees  # general employee

    assert (
        client.put(
            f"/api/v1/reuniones/{meeting_id}/asistencia/4",
            headers=auth(tokens["admin"]),
            json={"attended": True},
        ).status_code
        == 200
    )
    verified = client.post(f"/api/v1/reuniones/{meeting_id}/quorum/verificar", headers=auth(secretary_token))
    assert verified.status_code == 200
    assert verified.json()["member_count"] == 2
    assert verified.json()["present_count"] == 1
    assert verified.json()["required_count"] == 2
    assert verified.json()["verified"] is False
    assert verified.json()["verification_phase"] == "before_30_minutes"
    assert verified.json()["checked_at"]

    events = client.get("/api/v1/users/audit-events", headers=auth(tokens["admin"])).json()
    quorum_event = next(event for event in events if event["action"] == "meeting.quorum_verified")
    assert quorum_event["entity_id"] == str(meeting_id)
    assert "phase=before_30_minutes" in quorum_event["details"]
