import io
import pytest
from fpdf import FPDF
from fastapi.testclient import TestClient
from app.main import app
from app.config.data_category_mapping import resolve_target_category, get_category_metadata, SUMMARY_CARDS
from app.services.hospital_detector import detect_hospital_source

client = TestClient(app)


def generate_test_pdf(hospital_header: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    pdf.cell(w=0, h=10, text=hospital_header, new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", size=10)
    pdf.cell(w=0, h=8, text="Patient Name: Ramesh Kumar | MRN: MRN-V25-TEST | Age: 62 | Gender: Male", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(w=0, h=8, text="Admission Date: 01/09/2026 | Discharge Date: 05/09/2026", new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(w=0, h=6, text="Diagnosis: Acute Anterior Wall Myocardial Infarction, CAD - TVD\n"
                            "Procedure: Primary PCI to LAD with 3.0 x 38 mm Drug Eluting Stent (DES).\n"
                            "Troponin I: 3.4 ng/mL | S. Creatinine: 1.1 mg/dL\n"
                            "Post-procedure TIMI 3 flow achieved.\n"
                            "Medications: Tab. Ecosprin 150 mg OD, Tab. Brilinta 90 mg BD.")
    buffer = io.BytesIO()
    pdf.output(buffer)
    return buffer.getvalue()


def test_category_mapping_resolution():
    # Test mapping of various document and data type pairs
    assert resolve_target_category("echo_report", "echo_finding") == "key_imaging"
    assert resolve_target_category("cath_report", "procedure") == "procedures"
    assert resolve_target_category("prescription", "medication") == "medications"
    assert resolve_target_category("lab_report", "lab_result") == "lab_summary"
    
    # Test critical lab value redirect to critical_labs
    critical_lab = {
        "test_name": "Troponin I",
        "value": 5.4,
        "is_abnormal": True,
        "abnormality_direction": "critical_high",
        "clinical_significance": "critical"
    }
    assert resolve_target_category("lab_report", "lab_result", critical_lab) == "critical_labs"

    # Test category metadata lookup
    meta = get_category_metadata("primary_diagnosis")
    assert meta["priority"] == "critical"
    assert meta["title"] == "Primary Diagnosis"


def test_hospital_source_detector():
    # Apollo Hospital text (Home Hospital)
    apollo_text = "APOLLO HOSPITALS GREAMS ROAD, CHENNAI\nDepartment of Cardiology\nDischarge Summary"
    res1 = detect_hospital_source(apollo_text, home_hospital_name="Apollo Hospitals", home_hospital_city="Chennai")
    assert res1["hospital_name"] == "Apollo Hospitals"
    assert res1["is_external"] is False
    assert res1["detection_method"] == "regex_header"

    # External Hospital text (Fortis)
    fortis_text = "FORTIS ESCORTS HEART INSTITUTE, OKHLA ROAD, NEW DELHI\nCoronary Angiography Report"
    res2 = detect_hospital_source(fortis_text, home_hospital_name="Apollo Hospitals", home_hospital_city="Chennai")
    assert res2["hospital_name"] == "Fortis Healthcare"
    assert res2["is_external"] is True
    assert res2["hospital_city"] in ("New Delhi", "Delhi")

    # Diagnostic Center text (Thyrocare)
    thyro_text = "THYROCARE TECHNOLOGIES LIMITED\nCentral Processing Laboratory, Navi Mumbai\nAAROGYAM REPORT"
    res3 = detect_hospital_source(thyro_text, home_hospital_name="Apollo Hospitals", home_hospital_city="Chennai")
    assert res3["hospital_name"] == "Thyrocare Technologies"
    assert res3["hospital_type"] == "diagnostic_center"
    assert res3["is_external"] is True


def test_system_config_endpoints():
    # GET /api/v1/system/config
    get_res = client.get("/api/v1/system/config")
    assert get_res.status_code == 200
    data = get_res.json()
    assert "home_hospital_name" in data
    assert "home_hospital_city" in data

    # PATCH /api/v1/system/config
    patch_res = client.patch("/api/v1/system/config", json={
        "home_hospital_name": "Apollo Speciality Hospitals",
        "home_hospital_city": "Chennai"
    })
    assert patch_res.status_code == 200
    assert patch_res.json()["home_hospital_name"] == "Apollo Speciality Hospitals"


def test_document_accept_extraction_and_hospital_endpoints():
    # 1. Setup Patient and Encounter
    client.post("/api/v1/patients", json={
        "mrn": "MRN-V25-TEST",
        "name": "Category Test Patient",
        "age": 60,
        "gender": "Male"
    })
    enc_res = client.post("/api/v1/encounters", json={
        "patient_mrn": "MRN-V25-TEST",
        "admission_date": "2026-09-01",
        "primary_diagnosis": "Acute Anterior Wall MI",
        "admitting_doctor": "Dr. K. S. Sharma",
        "department": "Cardiology"
    })
    assert enc_res.status_code == 201
    enc_id = enc_res.json()["id"]

    # 2. Upload document to encounter
    pdf_bytes = generate_test_pdf("SIMS HOSPITAL, CHENNAI - Department of Cardiology")
    upload_res = client.post(
        f"/api/v1/encounters/{enc_id}/documents/upload",
        files={"file": ("sims_discharge.pdf", pdf_bytes, "application/pdf")}
    )
    assert upload_res.status_code == 201
    doc_data = upload_res.json()
    doc_id = doc_data["id"]
    assert doc_data["source_hospital_name"] == "SIMS Hospital"
    assert doc_data["is_external"] is True

    # 3. Test GET extracted-data
    ext_res = client.get(f"/api/v1/documents/{doc_id}/extracted-data")
    assert ext_res.status_code == 200
    items = ext_res.json()
    assert len(items) > 0

    item_id = items[0]["id"]
    # 4. Accept extraction gate
    accept_res = client.post(f"/api/v1/documents/{doc_id}/accept-extraction", json={
        "accepted_items": [item_id],
        "rejected_items": [],
        "modified_items": []
    })
    assert accept_res.status_code == 200
    assert accept_res.json()["accepted_count"] == 1

    # 5. Test POST set-hospital override
    set_hosp_res = client.post(f"/api/v1/documents/{doc_id}/set-hospital", json={
        "hospital_name": "Manipal Hospitals",
        "hospital_city": "Bengaluru",
        "hospital_type": "corporate_chain",
        "is_external": True
    })
    assert set_hosp_res.status_code == 200
    assert set_hosp_res.json()["source_hospital_name"] == "Manipal Hospitals"
    assert set_hosp_res.json()["hospital_detection_method"] == "doctor_override"

    # 6. Test category completeness endpoint
    cat_res = client.get(f"/api/v1/encounters/{enc_id}/category-completeness")
    assert cat_res.status_code == 200
    cat_data = cat_res.json()
    assert "categories" in cat_data
    assert "ready_to_generate" in cat_data
    assert len(cat_data["categories"]) > 0

    # 7. Test patient hospitals endpoint
    hosp_res = client.get("/api/v1/patients/MRN-V25-TEST/hospitals")
    assert hosp_res.status_code == 200
    hosp_data = hosp_res.json()
    assert isinstance(hosp_data, list)
    assert any(h["hospital_name"] == "Manipal Hospitals" for h in hosp_data)
