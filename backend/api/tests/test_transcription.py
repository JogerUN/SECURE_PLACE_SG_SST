from types import SimpleNamespace

from factories import auth
from factories import transcription_meeting_payload as meeting_payload
from sample_files import wav

from app.domains.meetings import transcription


def test_local_transcription_service_uses_spanish_cpu_model(monkeypatch):
    calls = {}

    class FakeModel:
        def transcribe(self, path, **kwargs):
            calls["path"] = path
            calls.update(kwargs)
            return iter([SimpleNamespace(text=" Hola "), SimpleNamespace(text="equipo.")]), SimpleNamespace(
                language="es"
            )

    monkeypatch.setattr(transcription, "_load_model", lambda: FakeModel())
    assert transcription.transcribe_audio("/private/audio/sample.wav") == "Hola equipo."
    assert calls == {"path": "/private/audio/sample.wav", "language": "es", "beam_size": 5}


def test_audio_transcription_review_edit_and_approval_are_private(client, tokens, monkeypatch):
    created_user = client.post(
        "/api/v1/users",
        headers=auth(tokens["admin"]),
        json={
            "email": "phase5.secretary@example.org",
            "password": "SecretaryPassphrase#42",
            "full_name": "COPASST Secretary",
            "role": "secretary",
        },
    )
    assert created_user.status_code == 201
    secretary_token = client.post(
        "/api/v1/auth/login",
        json={
            "email": "phase5.secretary@example.org",
            "password": "SecretaryPassphrase#42",
        },
    ).json()["access_token"]
    meeting = client.post("/api/v1/reuniones", headers=auth(tokens["admin"]), json=meeting_payload())
    assert meeting.status_code == 201
    meeting_id = meeting.json()["id"]
    uploaded = client.post(
        f"/api/v1/reuniones/{meeting_id}/audio",
        headers=auth(tokens["admin"]),
        files={"file": ("session.wav", wav(), "audio/wav")},
    )
    assert uploaded.status_code == 201
    recording_id = uploaded.json()["id"]
    assert uploaded.json()["transcription_status"] == "pending"
    assert (
        client.get(
            f"/api/v1/reuniones/{meeting_id}/audio/{recording_id}/transcripcion",
            headers=auth(tokens["employee"]),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/reuniones/{meeting_id}/audio/{recording_id}", headers=auth(tokens["employee"])
        ).status_code
        == 403
    )

    monkeypatch.setattr(
        "app.domains.meetings.recordings.transcribe_audio", lambda path: "Texto reconocido localmente."
    )
    transcribed = client.post(
        f"/api/v1/reuniones/{meeting_id}/audio/{recording_id}/transcribir", headers=auth(secretary_token)
    )
    assert transcribed.status_code == 200
    assert transcribed.json()["status"] == "in_review"
    assert transcribed.json()["content"] == "Texto reconocido localmente."
    assert transcribed.json()["generated_at"] is not None

    transcript_url = f"/api/v1/reuniones/{meeting_id}/audio/{recording_id}/transcripcion"
    edited = client.patch(
        transcript_url, headers=auth(tokens["admin"]), json={"content": "Texto revisado por una persona."}
    )
    assert edited.status_code == 200
    assert edited.json()["content"] == "Texto revisado por una persona."
    denied = client.post(f"{transcript_url}/aprobar", headers=auth(tokens["employee"]))
    assert denied.status_code == 403
    approved = client.post(f"{transcript_url}/aprobar", headers=auth(tokens["admin"]))
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewer_id"] == 1
    assert approved.json()["approved_at"] is not None
    assert (
        client.patch(
            transcript_url, headers=auth(tokens["admin"]), json={"content": "Cambio no permitido."}
        ).status_code
        == 409
    )
    listed = client.get(f"/api/v1/reuniones/{meeting_id}/audio", headers=auth(tokens["admin"])).json()
    assert listed[0]["transcription_status"] == "approved"
