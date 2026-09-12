from datetime import date
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_patient_registration_walkin():
    """Test UC-10: First-time walk-in patient registration."""
    payload = {
        "name": "Meera Krishnan",
        "age": 49,
        "gender": "Female",
        "date_of_birth": "1977-03-24",
        "blood_group": "A+",
        "phone": "+91 98450 77766",
        "email": "meera.k@example.com",
        "address": "55, 4th Main, Malleshwaram, Bengaluru",
        "emergency_contact_name": "R. Krishnan",
        "emergency_contact_phone": "+91 98450 77767",
        "referring_doctor": "Dr. S. Mukherjee",
        "referring_hospital": "Manipal Hospital",
        "insurance_provider": "HDFC ERGO Health",
        "insurance_policy_number": "HE-MED-99001",
        "chief_complaint": "Recurrent palpitations and atypical chest discomfort for 2 weeks",
        "encounter_type": "outpatient_consultation",
        "admitting_doctor": "Dr. K. S. Sharma"
    }

    response = client.post("/api/v1/patients/register", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert "patient" in data
    assert "encounter" in data
    assert data["patient"]["name"] == "Meera Krishnan"
    assert data["patient"]["mrn"].startswith("MRN-")
    assert data["patient"]["referring_hospital"] == "Manipal Hospital"
    assert data["patient"]["insurance_provider"] == "HDFC ERGO Health"
    assert data["encounter"]["encounter_type"] == "outpatient_consultation"
    assert data["encounter"]["notes"] == "Recurrent palpitations and atypical chest discomfort for 2 weeks"


def test_physical_examination_and_bmi_calculation():
    """Test UC-12: Physical examination findings creation and auto BMI calculation."""
    # 1. Register a patient first
    reg_payload = {
        "name": "Sunil Verma",
        "age": 58,
        "gender": "Male",
        "chief_complaint": "Exertional chest tightness",
        "encounter_type": "outpatient_consultation"
    }
    reg_res = client.post("/api/v1/patients/register", json=reg_payload)
    assert reg_res.status_code == 201
    enc_id = reg_res.json()["encounter"]["id"]

    exam_payload = {
        "heart_rate": 80,
        "bp_systolic": 130,
        "bp_diastolic": 82,
        "spo2": 99.0,
        "respiratory_rate": 18,
        "temperature": 98.6,
        "weight_kg": 70.0,
        "height_cm": 175.0,  # BMI = 70 / (1.75^2) = 22.86 -> 22.9
        "heart_sounds": "Normal S1 S2",
        "murmurs": "None",
        "jvp": "Normal",
        "pedal_edema": "None",
        "breath_sounds": "Clear bilaterally",
        "added_sounds": "None",
        "pallor": False,
        "cyanosis": False,
        "clubbing": False,
        "lymphadenopathy": False,
        "additional_findings": "Patient is comfortable at rest."
    }

    response = client.post(f"/api/v1/encounters/{enc_id}/examination", json=exam_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["bmi"] == 22.9
    assert data["heart_rate"] == 80

    # Test GET examination
    get_res = client.get(f"/api/v1/encounters/{enc_id}/examination")
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert get_data["bmi"] == 22.9
    assert get_data["bp_systolic"] == 130


def test_external_records_and_medical_history():
    """Test UC-11: External records querying and longitudinal medical history aggregation."""
    reg_payload = {
        "name": "Sunil Verma",
        "age": 58,
        "gender": "Male",
        "referring_doctor": "Dr. V. Rao",
        "referring_hospital": "Apollo Hospitals, Chennai",
        "chief_complaint": "Chest pain evaluation",
        "encounter_type": "outpatient_consultation"
    }
    reg_res = client.post("/api/v1/patients/register", json=reg_payload)
    assert reg_res.status_code == 201
    mrn = reg_res.json()["patient"]["mrn"]
    enc_id = reg_res.json()["encounter"]["id"]

    # Upload mock external document
    files = {"file": ("apollo_echo.pdf", b"%PDF-1.4 Mock Apollo Echo Content", "application/pdf")}
    upload_res = client.post(
        f"/api/v1/encounters/{enc_id}/documents/upload",
        files=files,
        data={
            "document_type": "2D Echocardiogram",
            "source_hospital": "Apollo Hospitals, Chennai",
            "document_date": "2026-07-15",
            "is_external": "true"
        }
    )
    assert upload_res.status_code == 201
    doc_data = upload_res.json()
    assert doc_data["is_external"] is True
    assert doc_data["source_hospital"] == "Apollo Hospitals, Chennai"

    # Query external records for patient
    ext_res = client.get(f"/api/v1/patients/{mrn}/external-records")
    assert ext_res.status_code == 200
    ext_records = ext_res.json()
    assert isinstance(ext_records, list)
    assert len(ext_records) == 1
    assert ext_records[0]["is_external"] is True
    assert ext_records[0]["source_hospital"] == "Apollo Hospitals, Chennai"

    # Query medical history profile
    history_res = client.get(f"/api/v1/patients/{mrn}/medical-history")
    assert history_res.status_code == 200
    hist = history_res.json()
    assert hist["patient_mrn"] == mrn
    assert hist["external_documents_count"] == 1


def test_consultation_summary_generation():
    """Test UC-12: AI Consultation Summary generation (10 sections)."""
    reg_payload = {
        "name": "Sunil Verma",
        "age": 58,
        "gender": "Male",
        "chief_complaint": "Chest pain evaluation",
        "encounter_type": "outpatient_consultation"
    }
    reg_res = client.post("/api/v1/patients/register", json=reg_payload)
    assert reg_res.status_code == 201
    enc_id = reg_res.json()["encounter"]["id"]

    # Save exam findings
    exam_payload = {
        "heart_rate": 76,
        "bp_systolic": 138,
        "bp_diastolic": 86,
        "temperature": 98.4,
        "spo2": 98.0,
        "respiratory_rate": 16,
        "weight_kg": 78.5,
        "height_cm": 172.0,
        "heart_sounds": "S1 S2 heard normally",
        "breath_sounds": "Bilateral vesicular"
    }
    client.post(f"/api/v1/encounters/{enc_id}/examination", json=exam_payload)

    # Generate consultation summary
    res = client.post(
        f"/api/v1/encounters/{enc_id}/consultation-summary/generate",
        json={"encounter_id": enc_id, "regenerate": True}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["summary_type"] == "consultation"
    assert "sections" in data
    assert len(data["sections"]) >= 8  # Typically 10 sections

