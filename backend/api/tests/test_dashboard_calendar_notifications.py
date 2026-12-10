from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest

from app.core.database import get_db
from app.domains.dashboard.metrics import dashboard_metrics
from app.main import app
from app.models import (
    AuditEvent,
    EmployeeProfile,
    Meeting,
    MeetingMinutes,
    SafetyReport,
    Training,
    User,
)

UTC = timezone.utc
NOW = datetime(2026, 12, 31, 23, tzinfo=UTC)
API = "/api/v1"


@pytest.fixture
def db(client):
    with contextmanager(app.dependency_overrides[get_db])() as session:
        yield session


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def event_values(start=NOW):
    return dict(
        title="Actividad",
        topic="Prevención",
        starts_at=start,
        ends_at=start + timedelta(hours=1),
        created_by=1,
    )


def test_empty_dashboard(client, tokens):
    url = API + "/dashboard/metricas"
    m = client.get(url, headers=headers(tokens["admin"])).json()
    assert (
        m["registered_employees"] == m["active_employees"] == m["approved_minutes"] == m["open_reports"] == 0
    )
    assert m["arl_affiliation_percent"] is None and m["quorum_verified_percent"] is None
    assert client.get(url, headers=headers(tokens["employee"])).status_code == 403


def test_profile_time_and_priority_metrics(db, client, tokens):
    for uid, arl in [
        (1, {"entidad_arl": " ARL Seguros SURA "}),
        (2, {}),
        (3, {"entidad_arl": " \t\n "}),
        (4, {"entidad_arl": "Otra"}),
    ]:
        db.add(EmployeeProfile(user_id=uid, nombres="Privado", apellidos="Reservado", arl_info=arl))
    db.get(User, 3).is_active = False
    # Bogotá: month starts Dec 1 05:00Z; week spans Dec 28 05:00Z to Jan 4 05:00Z.
    for instant in (
        "12-01T04:59",
        "12-01T05:00",
        "12-28T04:59",
        "12-28T05:00",
        "01-01T04:59",
        "01-01T05:00",
        "01-04T05:00",
    ):
        year = 2027 if instant.startswith("01") else 2026
        db.add(Training(**event_values(datetime.fromisoformat(f"{year}-{instant}+00:00")), instructor="X"))
    db.add(Training(**event_values(), instructor="X", status="cancelled"))
    for i, status in enumerate(("open", "in_review", "action_plan", "closed", "approved", "rejected")):
        db.add(
            SafetyReport(
                reporter_id=2,
                reference=f"R{i}",
                report_type="risk",
                status=status,
                location="Privado",
                classification="Texto clínico privado",
                description="Privado",
                occurred_at=NOW,
            )
        )
    db.commit()
    for rid, flag in [(1, True), (2, False)]:
        url = f"{API}/autorreportes/{rid}/prioridad"
        assert (
            client.patch(url, json={"is_priority": flag}, headers=headers(tokens["employee"])).status_code
            == 403
        )
        assert (
            client.patch(url, json={"is_priority": flag}, headers=headers(tokens["admin"])).status_code == 200
        )
    m = dashboard_metrics(db, NOW)
    assert (m["registered_employees"], m["arl_affiliation_percent"], m["arl_sura_percent"]) == (4, 50, 25)
    assert m["active_employees"] == 3
    assert (m["trainings_this_month"], m["trainings_this_week"]) == (4, 3)
    assert m["open_reports"] == 3 and m["open_reports_by_priority"] == {
        "priority": 1,
        "non_priority": 1,
        "unassessed": 1,
    }
    assert "Privado" not in str(m)


def test_historical_quorum_uses_evidence_at_approval(db):
    for i, (status, state) in enumerate(
        [("held", "approved")] * 3 + [("cancelled", "approved"), ("held", "draft")], 1
    ):
        meeting = Meeting(**event_values(), agenda="Agenda", location="Lugar", status=status)
        db.add(meeting)
        db.flush()
        db.add(MeetingMinutes(meeting_id=meeting.id, content="Privada", status=state, approved_at=NOW))
        for offset, result in (
            [(-3, True), (-2, False), (1, True)] if i == 1 else [] if i == 2 else [(-1, True)]
        ):
            db.add(
                AuditEvent(
                    actor_id=1,
                    action="meeting.quorum_verified",
                    entity_type="meeting",
                    entity_id=str(meeting.id),
                    occurred_at=NOW + timedelta(hours=offset),
                    details=f"phase=before_30_minutes;members=3;present=2;required=2;verified={result}",
                )
            )
    db.commit()
    m = dashboard_metrics(db, NOW + timedelta(days=100))
    assert (m["approved_minutes"], m["quorum_verified"], m["quorum_failed"], m["quorum_unrecorded"]) == (
        3,
        1,
        1,
        1,
    )
    assert m["quorum_verified_percent"] == 33.33


def test_calendar_visibility_overlap_offsets_and_cancellations(client, tokens):
    admin = headers(tokens["admin"])

    def schedule(resource, dates, **fields):
        data = dict(title="Prevención", topic="Capacitación", starts_at=dates[0], ends_at=dates[1], **fields)
        r = client.post(f"{API}/{resource}", headers=admin, json=data)
        assert r.status_code == 201, r.text
        return r.json()["id"]

    dates = ("2026-11-30T23:00:00-05:00", "2026-12-01T01:00:00-05:00")
    mid = schedule("reuniones", dates, location="Sala privada", agenda="Dato reservado")
    tid = schedule("capacitaciones", dates, participant_ids=[2], instructor="Persona privada")
    schedule(
        "capacitaciones",
        ("2027-01-01T00:00:00-05:00", "2027-01-01T01:00:00-05:00"),
        participant_ids=[2],
        instructor="Instructor",
    )
    ins = API + "/dashboard/inspecciones"
    body = {"title": "Inspección extintores", "scheduled_on": "2026-12-31"}
    assert client.post(ins, headers=headers(tokens["employee"]), json=body).status_code == 403
    iid = client.post(ins, headers=admin, json=body).json()["id"]
    url = API + "/dashboard/calendario?year=2026&month=12"

    def events(role, category="todos"):
        response = client.get(url + "&category=" + category, headers=headers(tokens[role]))
        assert response.status_code == 200
        return response.json()

    assert {e["category"] for e in events("admin")} == {"capacitacion", "inspeccion", "copasst"}
    assert {e["category"] for e in events("member")} == {"copasst", "inspeccion"}
    assert {e["category"] for e in events("employee")} == {"capacitacion", "inspeccion"}
    assert [e["category"] for e in events("other")] == ["inspeccion"]
    assert [e["id"] for e in events("admin", "copasst")] == [mid]
    training = events("admin", "capacitacion")[0]
    assert training["starts_at"] == "2026-12-01T04:00:00Z"
    assert not training["all_day"] and "Persona privada" not in str(training)
    inspection = events("admin", "inspeccion")[0]
    assert inspection["all_day"] and inspection["ends_at"] == "2027-01-01T05:00:00Z"
    assert client.get(url + "&category=inexistente", headers=admin).status_code == 422
    assert client.get(API + "/dashboard/calendario?year=2026&month=13", headers=admin).status_code == 422
    for path in (
        f"/reuniones/{mid}/cancel",
        f"/capacitaciones/{tid}/cancel",
        f"/dashboard/inspecciones/{iid}/cancel",
    ):
        assert client.patch(API + path, headers=admin).status_code == 200
    assert events("admin") == []


def test_recipient_inbox_read_state_and_rescheduling(client, tokens):
    inbox = API + "/notificaciones"
    admin, member, employee, other = (headers(tokens[r]) for r in ("admin", "member", "employee", "other"))
    starts = datetime.now(UTC) + timedelta(days=2)
    data = {
        "title": "Prevención",
        "topic": "Seguimiento",
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }
    mid = client.post(
        API + "/reuniones", headers=admin, json={**data, "agenda": "Tema reservado", "location": "Sala"}
    ).json()["id"]
    tid = client.post(
        API + "/capacitaciones",
        headers=admin,
        json={**data, "participant_ids": [2], "instructor": "Persona reservada"},
    ).json()["id"]
    for user, source in ((member, "meeting"), (employee, "training")):
        feed = client.get(inbox, headers=user).json()
        assert feed["unread_count"] == 1 and feed["items"][0]["source"] == source
        assert "reservad" not in str(feed)
        notice = feed["items"][0]
        url = f"{inbox}/{source}/{notice['id']}/leida"
        assert client.put(url, headers=other).status_code == 404
        assert client.put(url, headers=user).status_code == 204
        first = client.get(inbox, headers=user).json()["items"][0]["read_at"]
        assert first and client.put(url, headers=user).status_code == 204
        assert client.get(inbox, headers=user).json()["items"][0]["read_at"] == first
        assert client.get(inbox + "?unread_only=true", headers=user).json() == {
            "unread_count": 0,
            "items": [],
        }
    assert client.patch(f"{API}/reuniones/{mid}", headers=admin, json={"title": data["title"]}).is_success
    assert len(client.get(inbox, headers=member).json()["items"]) == 1
    assert client.patch(
        f"{API}/capacitaciones/{tid}",
        headers=admin,
        json={"starts_at": (starts + timedelta(minutes=1)).isoformat()},
    ).is_success
    feed = client.get(inbox, headers=employee).json()
    assert feed["unread_count"] == len(feed["items"]) == 1
    assert client.patch(f"{API}/capacitaciones/{tid}/cancel", headers=admin).is_success
    assert client.get(inbox, headers=employee).json()["items"] == []
    assert client.patch(f"{API}/reuniones/{mid}/cancel", headers=admin).is_success
    notices = client.get(inbox, headers=member).json()
    assert notices["unread_count"] == 1 and notices["items"][0]["title"] == "Reunión cancelada"
    assert client.get(inbox, headers=other).json()["unread_count"] == 0


def test_risk_notices_privacy_deduplication_and_paging(client, tokens):
    base = API + "/autorreportes"
    inbox = API + "/notificaciones"
    admin, employee, other, member = (headers(tokens[r]) for r in ("admin", "employee", "other", "member"))
    data = {
        "report_type": "unsafe_condition",
        "location": "Sede privada",
        "description": "Descripción sensible",
        "classification": "Clasificación privada",
        "occurred_at": NOW.isoformat(),
    }
    ids = [client.post(base, headers=employee, json=data).json()["id"] for _ in range(5)]
    medical = client.post(
        base, headers=employee, json={**data, "report_type": "sick_leave", "days_granted": 3}
    ).json()["id"]
    page = client.get(inbox, headers=admin).json()
    assert page["unread_count"] == 6 and len(page["items"]) == 4
    assert set(x["entity_id"] for x in page["items"]).isdisjoint(
        x["entity_id"] for x in client.get(inbox + "?offset=4", headers=admin).json()["items"]
    )
    assert all(x["kind"] == "report_created" for x in page["items"])
    assert "privada" not in str(page) and "sensible" not in str(page) and "sick_leave" not in str(page)
    assert client.get(inbox, headers=employee).json()["items"] == []
    url = f"{base}/{ids[0]}/alertas-riesgo"
    targets = {"recipient_ids": [3, 3]}
    assert client.post(url, headers=member, json=targets).status_code == 403
    assert client.post(url, headers=admin, json={"recipient_ids": [3, 999]}).status_code == 422
    assert client.get(inbox, headers=other).json()["unread_count"] == 0
    assert client.post(url, headers=admin, json=targets).json() == {"created": 1}
    assert client.post(url, headers=admin, json=targets).json() == {"created": 0}
    assert client.post(f"{base}/{medical}/alertas-riesgo", headers=admin, json=targets).status_code == 409
    notice = client.get(inbox, headers=other).json()["items"][0]
    assert notice["entity_id"] is None and notice["kind"] == "risk_alert"
    url = f"{inbox}/report/{notice['id']}/leida"
    assert client.put(url, headers=employee).status_code == 404
    assert client.put(url, headers=other).status_code == 204
    audit = client.get(API + "/users/audit-events", headers=admin).json()
    assert sum(row["action"] == "report.risk_alert_sent" for row in audit) == 1
