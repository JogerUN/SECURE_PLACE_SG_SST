from factories import auth, report_payload


def test_unsafe_conditions_acts_and_incidents_are_private_to_reporter(client, tokens):
    report_ids = []
    for report_type in ("unsafe_condition", "unsafe_act", "incident"):
        response = client.post(
            "/api/v1/autorreportes", headers=auth(tokens["employee"]), json=report_payload(report_type)
        )
        assert response.status_code == 201
        assert response.json()["report_type"] == report_type
        assert response.json()["reference"].startswith("SP-")
        assert "evidence_key" not in response.json()
        report_ids.append(response.json()["id"])

    own = client.get("/api/v1/autorreportes", headers=auth(tokens["employee"])).json()
    other = client.get("/api/v1/autorreportes", headers=auth(tokens["other"])).json()
    admin = client.get("/api/v1/autorreportes", headers=auth(tokens["admin"])).json()
    assert set(report_ids).issubset({item["id"] for item in own})
    assert all(item["reporter_id"] != 2 for item in other)
    assert set(report_ids).issubset({item["id"] for item in admin})


def test_incapacity_requires_days_and_rejection_justification(client, tokens):
    missing_days = report_payload("sick_leave")
    del missing_days["days_granted"]
    assert (
        client.post("/api/v1/autorreportes", headers=auth(tokens["employee"]), json=missing_days).status_code
        == 422
    )

    created = client.post(
        "/api/v1/autorreportes", headers=auth(tokens["employee"]), json=report_payload("sick_leave")
    )
    report_id = created.json()["id"]
    no_reason = client.patch(
        f"/api/v1/autorreportes/{report_id}/decision",
        headers=auth(tokens["admin"]),
        json={"status": "rejected"},
    )
    assert no_reason.status_code == 422
    short_reason = client.patch(
        f"/api/v1/autorreportes/{report_id}/decision",
        headers=auth(tokens["admin"]),
        json={"status": "rejected", "reason": "No"},
    )
    assert short_reason.status_code == 422
    rejected = client.patch(
        f"/api/v1/autorreportes/{report_id}/decision",
        headers=auth(tokens["admin"]),
        json={"status": "rejected", "reason": "Certificado incompleto, se rechaza"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["decision_reason"] == "Certificado incompleto, se rechaza"
