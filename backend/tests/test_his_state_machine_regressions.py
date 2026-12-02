"""Regression tests for IPD/OPD state-machine guards, scope filter and atomic registration."""

from tests.test_his_patient_360_scenarios_18 import his_env  # noqa: F401  (shared fixture)


def _register(client, headers, mode="OPD", name="Guard Patient"):
    body = {
        "name": name,
        "age": 55,
        "gender": "Male",
        "encounter_mode": mode,
        "reason_for_visit": "Chest pain",
        "chief_complaint": "Chest pain",
    }
    if mode == "IPD":
        body.update({"ward": "CCU", "bed": "CCU-11"})
    r = client.post("/api/v1/workspace/patients/register", headers=headers, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_double_discharge_rejected(his_env):  # noqa: F811
    client, _, auth_headers, _ = his_env
    h = auth_headers("dr.sharma")
    enc_id = _register(client, h, "IPD", "Double Discharge")["encounter"]["id"]
    ok = client.post(f"/api/v1/encounters/{enc_id}/discharge", headers=h, json={"discharge_condition": "Stable"})
    assert ok.status_code == 200
    again = client.post(f"/api/v1/encounters/{enc_id}/discharge", headers=h, json={"discharge_condition": "Changed"})
    assert again.status_code == 409


def test_double_opd_conversion_rejected(his_env):  # noqa: F811
    client, _, auth_headers, _ = his_env
    h = auth_headers("dr.sharma")
    opd_id = _register(client, h, "OPD", "Double Convert")["encounter"]["id"]
    payload = {"reason_for_admission": "ACS", "ward": "CCU", "bed": "CCU-12"}
    assert client.post(f"/api/v1/encounters/{opd_id}/admit", headers=h, json=payload).status_code == 201
    second = client.post(f"/api/v1/encounters/{opd_id}/admit", headers=h, json=payload)
    assert second.status_code == 409


def test_converted_opd_is_read_only(his_env):  # noqa: F811
    client, _, auth_headers, _ = his_env
    h = auth_headers("dr.sharma")
    opd_id = _register(client, h, "OPD", "Readonly Convert")["encounter"]["id"]
    client.post(
        f"/api/v1/encounters/{opd_id}/admit",
        headers=h,
        json={"reason_for_admission": "ACS", "ward": "CCU", "bed": "CCU-13"},
    )
    done = client.post(f"/api/v1/encounters/{opd_id}/complete", headers=h, json={"visit_status": "COMPLETED"})
    assert done.status_code == 409


def test_pending_review_scope_filters_directory(his_env):  # noqa: F811
    client, _, auth_headers, _ = his_env
    h = auth_headers("dr.sharma")
    allp = client.get("/api/v1/physicians/me/patients?page_size=100", headers=h).json()
    pend = client.get("/api/v1/physicians/me/patients?scope=pending_review&page_size=100", headers=h).json()
    assert pend["total"] <= allp["total"]
    assert all(i["review_status"] == "PENDING_REVIEW" for i in pend["items"])


def test_registration_is_atomic_on_failure(his_env, monkeypatch):  # noqa: F811
    client, db, auth_headers, _ = his_env
    from app.clinical_workspace.service import ClinicalWorkspaceService
    from app.models.db import Patient

    h = auth_headers("dr.sharma")

    def boom(self, *a, **k):
        raise RuntimeError("simulated failure after encounter")

    monkeypatch.setattr(ClinicalWorkspaceService, "_serialize_encounter", boom)
    try:
        client.post(
            "/api/v1/workspace/patients/register",
            headers=h,
            json={
                "name": "Atomic Failure Patient",
                "age": 40,
                "gender": "Male",
                "encounter_mode": "OPD",
                "reason_for_visit": "x",
                "chief_complaint": "x",
            },
        )
    except RuntimeError:
        pass
    db.rollback()
    assert db.query(Patient).filter(Patient.name == "Atomic Failure Patient").count() == 0
