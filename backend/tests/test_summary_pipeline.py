from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_full_summary_generation_and_approval_workflow():
    # 1. Setup Patient and Encounter
    p_res = client.post("/api/v1/patients", json={
        "mrn": "MRN-SUMM-TEST",
        "name": "Summary Test Patient",
        "age": 60,
        "gender": "Male"
    })
    assert p_res.status_code == 201

    enc_res = client.post("/api/v1/encounters", json={
        "patient_mrn": "MRN-SUMM-TEST",
        "admission_date": "2026-09-01",
        "primary_diagnosis": "Acute STEMI, CAD"
    })
    assert enc_res.status_code == 201
    enc_id = enc_res.json()["id"]

    # 2. Generate Discharge Summary via LangGraph
    gen_res = client.post(f"/api/v1/encounters/{enc_id}/summary/generate", json={
        "encounter_id": enc_id,
        "document_ids": [],
        "regenerate": False
    })
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    summary_id = gen_data["summary_id"]
    assert gen_data["status"] == "draft"
    assert len(gen_data["sections"]) == 11

    # 3. Get Summary Details
    get_res = client.get(f"/api/v1/summaries/{summary_id}")
    assert get_res.status_code == 200
    summary_detail = get_res.json()
    assert summary_detail["id"] == summary_id
    assert len(summary_detail["sections"]) == 11

    # 4. Patch a Section
    patch_res = client.patch(
        f"/api/v1/summaries/{summary_id}/sections/hospital_course",
        json={"content": "Updated hospital course by attending cardiologist. Patient fully recovered."}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_edited"] is True

    # 5. Approve Summary
    approve_res = client.post(
        f"/api/v1/summaries/{summary_id}/approve",
        json={"approved_by": "Dr. K. S. Sharma"}
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"
    assert approve_res.json()["approved_by"] == "Dr. K. S. Sharma"

    # 6. Export PDF
    pdf_res = client.get(f"/api/v1/summaries/{summary_id}/export/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert len(pdf_res.content) > 1000
    assert pdf_res.content[:4] == b"%PDF"
