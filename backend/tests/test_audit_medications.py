from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.repositories.medication_repo import MedicationRepository

client = TestClient(app)


def test_medication_diff_and_audit_logging():
    # 1. Setup Patient
    mrn = "MRN-MED-TEST"
    client.post("/api/v1/patients", json={
        "mrn": mrn,
        "name": "Med Test Patient",
        "age": 65,
        "gender": "Male"
    })

    # 2. Setup Encounter 1 (Previous visit)
    enc1 = client.post("/api/v1/encounters", json={
        "patient_mrn": mrn,
        "admission_date": "2026-05-01",
        "primary_diagnosis": "Unstable Angina"
    }).json()
    enc1_id = enc1["id"]

    # 3. Setup Encounter 2 (Current visit)
    enc2 = client.post("/api/v1/encounters", json={
        "patient_mrn": mrn,
        "admission_date": "2026-09-01",
        "primary_diagnosis": "STEMI, Post-PCI"
    }).json()
    enc2_id = enc2["id"]

    # Seed meds for enc1 and enc2 via repo
    db = SessionLocal()
    med_repo = MedicationRepository(db)
    try:
        # Enc1: Aspirin 75mg, Atorvastatin 40mg, Metoprolol 25mg
        med_repo.create({
            "encounter_id": enc1_id,
            "drug_name": "Ecosprin",
            "generic_name": "Aspirin",
            "dose": "75mg",
            "frequency": "OD",
            "route": "Oral",
            "status": "continued"
        })
        med_repo.create({
            "encounter_id": enc1_id,
            "drug_name": "Atorva",
            "generic_name": "Atorvastatin",
            "dose": "40mg",
            "frequency": "HS",
            "route": "Oral",
            "status": "continued"
        })

        # Enc2: Aspirin 150mg (modified), Atorva 80mg (modified), Brilinta 90mg (new)
        m_curr = med_repo.create({
            "encounter_id": enc2_id,
            "drug_name": "Ecosprin",
            "generic_name": "Aspirin",
            "dose": "150mg",
            "frequency": "OD",
            "route": "Oral",
            "status": "modified"
        })
        med_repo.create({
            "encounter_id": enc2_id,
            "drug_name": "Brilinta",
            "generic_name": "Ticagrelor",
            "dose": "90mg",
            "frequency": "BD",
            "route": "Oral",
            "status": "new"
        })
        curr_med_id = m_curr.id
    finally:
        db.close()

    # 4. Test diff endpoint
    diff_res = client.get(f"/api/v1/patients/{mrn}/medications/diff?encounter_current={enc2_id}&encounter_previous={enc1_id}")
    assert diff_res.status_code == 200
    diff = diff_res.json()
    assert any(m["drug_name"] == "Brilinta" for m in diff["added"])
    assert any(m["drug_name"] == "Ecosprin" for m in diff["modified"])

    # 5. Patch a medication
    patch_res = client.patch(f"/api/v1/medications/{curr_med_id}", json={"dose": "75mg", "verified_by_doctor": True})
    assert patch_res.status_code == 200
    assert patch_res.json()["dose"] == "75mg"
    assert patch_res.json()["verified_by_doctor"] is True

    # 6. Verify Audit Logs recorded
    audit_res = client.get("/api/v1/audit-logs")
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert audit_data["total"] > 0

    # Verify audit summary
    summary_res = client.get("/api/v1/audit-logs/summary")
    assert summary_res.status_code == 200
    assert summary_res.json()["total_actions"] > 0
