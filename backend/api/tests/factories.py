"""Constructores y datos sintéticos compartidos por las pruebas de API."""

from datetime import datetime, timedelta, timezone


def make_profile(client, admin_token, user_id=2):
    return client.post(
        "/api/v1/employees",
        headers=auth(admin_token),
        json={
            "user_id": user_id,
            "nombres": "Empleado",
            "apellidos": "Prueba",
            "cedula": "CC-001234",
            "cargo": "Analista SST",
            "datos_sociodemograficos": {
                "edad": 32,
                "genero": "No especificado",
                "escolaridad": "Universitaria",
                "estrato": 3,
                "estado_civil": "Soltero",
                "contacto_emergencia": "Contacto de prueba",
            },
            "datos_salud": {"alergias_relevantes": "Ninguna"},
            "contrato_modalidad": {
                "tipo_contrato": "Término indefinido",
                "modalidad_trabajo": "Presencial",
                "eps": "EPS de prueba",
                "antiguedad": "2 años",
            },
            "arl_info": {"entidad_arl": "ARL de prueba"},
            "datos_psicosociales": {
                "fecha_aplicacion_oficial": "2026-01-10",
                "nivel_intralaboral": "Medio",
                "nivel_extralaboral": "Bajo",
                "proxima_aplicacion": "2027-01-10",
            },
        },
    )


def meeting_payload(kind="ordinary"):
    starts = datetime.now(timezone.utc) + timedelta(days=5)
    return {
        "title": "Sesión COPASST",
        "meeting_type": kind,
        "modality": "virtual",
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
        "topic": "Seguimiento de compromisos",
        "agenda": "Revisión de riesgos y compromisos pendientes",
        "location": "https://meet.example.org/copasst",
    }


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def report_payload(report_type):
    data = {
        "report_type": report_type,
        "classification": "Reporte de prueba",
        "location": "Bodega principal",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "description": "Descripción suficiente para el reporte de prueba.",
    }
    if report_type == "sick_leave":
        data["days_granted"] = 4
    return data


def transcription_meeting_payload():
    starts = datetime.now(timezone.utc) + timedelta(days=3)
    return {
        "title": "Reunión COPASST",
        "meeting_type": "ordinary",
        "modality": "in_person",
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
        "topic": "Seguimiento SST",
        "agenda": "Revisión de compromisos",
        "location": "Bogotá",
    }


TEXT = "Se revisaron las rutas de evacuación. El comité aprobó el simulacro. Ana coordinará la capacitación."


def signed(key, message):
    return {
        "public_key": key.verify_key.encode().hex(),
        "signature": key.sign(message.encode()).signature.hex(),
    }


def enrollment(key, uid, password):
    pub = key.verify_key.encode().hex()
    message = f"Secure Place COPASST/key/v1\nuser={uid}\npublic_key={pub}\n"
    return {"public_key": pub, "password": password, "proof": key.sign(message.encode()).signature.hex()}


def create_acta(client, admin, attendees=(4,), approved=True):
    meeting = client.post(MEETINGS_API, headers=admin, json=meeting_payload())
    assert meeting.status_code == 201
    mid = meeting.json()["id"]
    for uid in attendees:
        assert client.put(
            f"{MEETINGS_API}/{mid}/asistencia/{uid}", headers=admin, json={"attended": True}
        ).is_success
    result = client.post(f"{MEETINGS_API}/actas", headers=admin, json={"meeting_id": mid, "content": CONTENT})
    assert result.status_code == 201
    url = f"{MEETINGS_API}/actas/{result.json()['id']}"
    if approved:
        assert client.patch(url, headers=admin, json={"content": CONTENT, "status": "in_review"}).is_success
        assert client.post(url + "/aprobar", headers=admin).is_success
    return mid, url


MEMBER_PASSWORD = "MemberPassphrase!42"

CONTENT = "Sesión histórica. Revisión de la señalización: acción aprobada por el comité."

MEETINGS_API = "/api/v1/reuniones"
