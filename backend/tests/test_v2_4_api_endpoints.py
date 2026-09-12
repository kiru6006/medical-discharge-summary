import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def test_encounter_id():
    reg_resp = client.post("/api/v1/patients/register", json={
        "name": "Arjun Patel",
        "age": 52,
        "gender": "male",
        "chief_complaint": "Acute retrosternal chest pain radiating to left arm",
        "encounter_type": "inpatient",
    })
    assert reg_resp.status_code == 201
    return reg_resp.json()["encounter"]["id"]


def test_pipeline_status_endpoint(test_encounter_id):
    response = client.get(f"/api/v1/encounters/{test_encounter_id}/pipeline-status")
    assert response.status_code == 200
    data = response.json()
    assert data["encounter_id"] == test_encounter_id
    assert "documents" in data
    assert "summary_generation_possible" in data
    assert isinstance(data["documents"], list)


def test_lab_summary_endpoint(test_encounter_id):
    response = client.get(f"/api/v1/encounters/{test_encounter_id}/lab-summary")
    assert response.status_code == 200
    data = response.json()
    assert data["encounter_id"] == test_encounter_id
    assert "categories" in data
    assert "missing_expected_tests" in data
    assert isinstance(data["categories"], dict)


def test_document_diagnostic_endpoint(test_encounter_id):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(200, 10, text="APOLLO HOSPITALS CARDIOLOGY", ln=1)
    pdf.cell(200, 10, text="Patient presented with acute chest pain and diaphoresis.", ln=1)
    pdf.cell(200, 10, text="Troponin I: 2.1 ng/mL (High). Echo LVEF: 40%.", ln=1)
    pdf.cell(200, 10, text="Aspirin 75mg given. ECG: ST elevation anterior leads.", ln=1)
    pdf_bytes = bytes(pdf.output())

    upload_resp = client.post(
        f"/api/v1/encounters/{test_encounter_id}/documents/upload",
        files={"file": ("lab_report.pdf", pdf_bytes, "application/pdf")},
        data={"document_type": "lab_report"}
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["id"]

    diag_resp = client.get(f"/api/v1/documents/{doc_id}/diagnostic")
    assert diag_resp.status_code == 200
    diag = diag_resp.json()
    assert diag["document_id"] == doc_id
    assert "extraction_method" in diag
    assert "extracted_char_count" in diag
    assert "extraction_warnings" in diag

    # Test re-extract endpoint
    re_resp = client.post(f"/api/v1/documents/{doc_id}/re-extract")
    assert re_resp.status_code == 200
    assert re_resp.json()["id"] == doc_id


