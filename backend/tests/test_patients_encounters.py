from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_and_search_patient():
    # 1. Create Patient
    payload = {
        "mrn": "MRN-TEST-001",
        "name": "Ramesh Kumar Test",
        "age": 62,
        "gender": "Male",
        "phone": "+919876543210",
        "blood_group": "B+"
    }
    res = client.post("/api/v1/patients", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["mrn"] == "MRN-TEST-001"
    assert data["name"] == "Ramesh Kumar Test"

    # 2. Fuzzy Search
    search_res = client.get("/api/v1/patients?search=Ramesh")
    assert search_res.status_code == 200
    search_data = search_res.json()
    assert search_data["total"] >= 1
    assert any(p["mrn"] == "MRN-TEST-001" for p in search_data["items"])

    # 3. Get by MRN
    get_res = client.get("/api/v1/patients/MRN-TEST-001")
    assert get_res.status_code == 200
    assert get_res.json()["mrn"] == "MRN-TEST-001"

    # 4. Update Patient
    patch_res = client.patch("/api/v1/patients/MRN-TEST-001", json={"age": 63})
    assert patch_res.status_code == 200
    assert patch_res.json()["age"] == 63


def test_create_encounter_and_details():
    # Setup Patient first
    client.post("/api/v1/patients", json={
        "mrn": "MRN-TEST-001",
        "name": "Ramesh Kumar Test",
        "age": 62,
        "gender": "Male"
    })

    # Create encounter for patient
    enc_payload = {
        "patient_mrn": "MRN-TEST-001",
        "admission_date": "2026-09-01",
        "primary_diagnosis": "Acute STEMI, CAD",
        "secondary_diagnoses": ["Hypertension", "Type 2 Diabetes"],
        "admitting_doctor": "Dr. K. S. Sharma",
        "department": "Cardiology"
    }
    res = client.post("/api/v1/encounters", json=enc_payload)
    assert res.status_code == 201
    enc = res.json()
    encounter_id = enc["id"]
    assert enc["primary_diagnosis"] == "Acute STEMI, CAD"

    # Get encounter details
    detail_res = client.get(f"/api/v1/encounters/{encounter_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["patient"]["mrn"] == "MRN-TEST-001"
    assert detail["status"] == "active"
