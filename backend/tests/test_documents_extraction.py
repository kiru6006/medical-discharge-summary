import io
from fpdf import FPDF
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def generate_sample_cardio_pdf() -> bytes:
    """Generate a clean 2-page Cardiology Discharge PDF using fpdf2."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    pdf.cell(txt="DISCHARGE SUMMARY - CARDIOLOGY DEPARTMENT", ln=1, align="C")
    pdf.set_font("Helvetica", size=10)
    pdf.cell(txt="Patient Name: Ramesh Kumar | MRN: MRN-TEST-001 | Age: 62 | Gender: Male", ln=1)
    pdf.cell(txt="Admission Date: 01/09/2026 | Discharge Date: 05/09/2026", ln=1)
    pdf.multi_cell(w=0, txt="Diagnosis: Acute Anterior Wall Myocardial Infarction, CAD - TVD\n"
                            "Procedure: Primary PCI to LAD with 3.0 x 38 mm Drug Eluting Stent (DES).\n"
                            "Post-procedure TIMI 3 flow achieved with no dissection or distal embolization.")

    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(txt="DISCHARGE MEDICATIONS", ln=1)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(w=0, txt="1. Tab. Ecosprin (Aspirin) 150 mg OD - Oral (Continued)\n"
                            "2. Tab. Brilinta (Ticagrelor) 90 mg BD - Oral (New)\n"
                            "3. Tab. Atorva (Atorvastatin) 80 mg HS - Oral (Modified)\n"
                            "4. Tab. Metolar XR 25 mg OD - Oral (New)")

    buffer = io.BytesIO()
    pdf.output(buffer)
    return buffer.getvalue()


def test_document_upload_and_pymupdf_extraction():
    # 1. Setup Patient and Encounter
    p_res = client.post("/api/v1/patients", json={
        "mrn": "MRN-DOC-TEST",
        "name": "Doc Test Patient",
        "age": 58,
        "gender": "Female"
    })
    mrn = p_res.json()["mrn"]

    enc_res = client.post("/api/v1/encounters", json={
        "patient_mrn": mrn,
        "admission_date": "2026-09-02",
        "primary_diagnosis": "NSTEMI"
    })
    encounter_id = enc_res.json()["id"]

    # 2. Generate PDF and upload
    pdf_bytes = generate_sample_cardio_pdf()
    files = {
        "file": ("discharge_summary.pdf", pdf_bytes, "application/pdf")
    }
    data = {
        "document_type": "discharge_summary"
    }

    upload_res = client.post(f"/api/v1/encounters/{encounter_id}/documents/upload", files=files, data=data)
    assert upload_res.status_code == 201
    doc = upload_res.json()
    assert doc["file_name"] == "discharge_summary.pdf"
    assert doc["file_type"] == "pdf"
    assert doc["extraction_status"] == "completed"
    assert doc["page_count"] == 2

    # 3. Verify extracted text endpoint
    doc_id = doc["id"]
    text_res = client.get(f"/api/v1/documents/{doc_id}/text")
    assert text_res.status_code == 200
    text_data = text_res.json()
    assert "DISCHARGE SUMMARY" in text_data["text"]
    assert "Ecosprin" in text_data["text"]
    assert "Ticagrelor" in text_data["text"]
    assert text_data["page_count"] == 2
