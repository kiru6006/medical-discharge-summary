"""
Automated Test Suite for all 18 Mandatory HIS, IPD/OPD, Authorization, Dataset Provenance,
and Patient 360° Clinical Workspace Scenarios (Section 40 of Master Implementation Prompt).
"""

from datetime import date
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.db import Patient, Encounter, DischargeSummary
from app.clinical_workspace.demo_seed import ensure_his_demo_seed
from app.verification.models import SummaryClaim, GoldStandardAnnotation


@pytest.fixture
def his_env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    db = TestingSession()
    seed_info = ensure_his_demo_seed(db)
    client = TestClient(app)

    def auth_headers(username: str) -> dict[str, str]:
        resp = client.post("/api/v1/auth/login", json={"username": username, "demo_pin": "demo123"})
        assert resp.status_code == 200, resp.text
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    yield client, db, auth_headers, seed_info

    db.close()
    app.dependency_overrides.clear()


def test_scenario_01_new_opd_patient_registration_persists_and_appears_in_list(his_env):
    client, db, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    res = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Karthik Venkataraman",
            "age": 54,
            "gender": "Male",
            "phone": "+919900112233",
            "department": "cardiology",
            "encounter_mode": "OPD",
            "visit_type": "First Consultation",
            "reason_for_visit": "Exertional chest tightness",
            "chief_complaint": "Retrosternal tightness on walking 2 flights of stairs",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    mrn = body["patient"]["mrn"]
    assert body["patient"]["data_source"] == "MANUAL_ENTRY"
    assert body["encounter"]["encounter_mode"] == "OPD"
    assert body["encounter"]["clinical_status_code"] == "REGISTERED"

    # Appears in physician directory
    dir_res = client.get(f"/api/v1/physicians/me/patients?search={mrn}", headers=headers)
    assert dir_res.status_code == 200
    assert any(item["mrn"] == mrn for item in dir_res.json()["items"])


def test_scenario_02_returning_patient_new_encounter_without_duplicating_patient(his_env):
    client, db, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    r1 = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Meera Sundaram",
            "age": 61,
            "gender": "Female",
            "phone": "+919811223344",
            "encounter_mode": "OPD",
            "reason_for_visit": "Initial hypertension consult",
            "chief_complaint": "Elevated home BP readings",
        },
    )
    assert r1.status_code == 201
    mrn = r1.json()["patient"]["mrn"]
    total_patients_before = db.query(Patient).filter(Patient.mrn == mrn).count()
    assert total_patients_before == 1

    # Returning visit attached via existing_patient_mrn
    r2 = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "existing_patient_mrn": mrn,
            "name": "Meera Sundaram",
            "gender": "Female",
            "encounter_mode": "OPD",
            "visit_type": "Follow-up",
            "reason_for_visit": "2-week BP medication titration check",
            "chief_complaint": "BP well controlled on Telmisartan",
        },
    )
    assert r2.status_code == 201
    assert db.query(Patient).filter(Patient.mrn == mrn).count() == 1

    ov = client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=headers)
    assert ov.status_code == 200
    assert len(ov.json()["encounters"]) == 2


def test_scenario_03_new_ipd_admission_ward_bed_and_physician_access(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    dash_before = client.get("/api/v1/physicians/me/dashboard", headers=headers).json()

    res = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Rajeshwar Prasad",
            "age": 68,
            "gender": "Male",
            "encounter_mode": "IPD",
            "admission_type": "Emergency",
            "ward": "CCU",
            "room": "CCU-1",
            "bed": "CCU-09",
            "reason_for_visit": "Acute anterior STEMI",
            "chief_complaint": "Severe crushing chest pain with diaphoresis",
        },
    )
    assert res.status_code == 201, res.text
    enc = res.json()["encounter"]
    assert enc["encounter_mode"] == "IPD"
    assert enc["clinical_status_code"] == "ADMITTED"
    assert enc["inpatient_details"]["ward"] == "CCU"
    assert enc["inpatient_details"]["bed"] == "CCU-09"

    dash_after = client.get("/api/v1/physicians/me/dashboard", headers=headers).json()
    assert dash_after["active_ipd_admissions_count"] == dash_before["active_ipd_admissions_count"] + 1


def test_scenario_04_opd_to_ipd_conversion_preserves_original_opd(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Srinivasulu Naidu",
            "age": 59,
            "gender": "Male",
            "encounter_mode": "OPD",
            "reason_for_visit": "Unstable angina evaluation",
            "chief_complaint": "Rest angina episode this morning",
        },
    ).json()
    mrn = reg["patient"]["mrn"]
    opd_id = reg["encounter"]["id"]

    conv = client.post(
        f"/api/v1/encounters/{opd_id}/admit",
        headers=headers,
        json={
            "admission_type": "OPD-to-IPD Escalation",
            "reason_for_admission": "Dynamic ECG ST depression in OPD",
            "ward": "CCU",
            "room": "CCU-A",
            "bed": "CCU-03",
            "initial_assessment": "Admit for urgent coronary angiography",
        },
    )
    assert conv.status_code == 200, conv.text
    c_body = conv.json()
    assert c_body["preserved_opd_encounter"]["id"] == opd_id
    assert c_body["preserved_opd_encounter"]["clinical_status_code"] == "CONVERTED_TO_IPD"

    ipd_enc = c_body["new_ipd_encounter"]
    assert ipd_enc["encounter_mode"] == "IPD"
    assert ipd_enc["referring_encounter_id"] == opd_id

    ov = client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=headers).json()
    assert len(ov["encounters"]) == 2


def test_scenario_05_multi_physician_care_team_shared_access(his_env):
    client, _, auth_headers, _ = his_env
    sharma_hdr = auth_headers("dr.sharma")
    menon_hdr = auth_headers("dr.menon")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=sharma_hdr,
        json={
            "name": "Shared Care Patient",
            "age": 63,
            "gender": "Female",
            "encounter_mode": "IPD",
            "ward": "Cardiology Ward A",
            "bed": "CW-12",
            "reason_for_visit": "Biventricular heart failure",
            "chief_complaint": "Progressive dyspnea NYHA III",
        },
    ).json()
    mrn = reg["patient"]["mrn"]
    enc_id = reg["encounter"]["id"]

    # Find dr.menon's professional id
    menon_me = client.get("/api/v1/physicians/me", headers=menon_hdr).json()

    assign_res = client.post(
        f"/api/v1/encounters/{enc_id}/assignments",
        headers=sharma_hdr,
        json={
            "professional_id": menon_me["id"],
            "role_in_encounter": "consulting_physician",
            "access_scope": "FULL_CLINICAL",
        },
    )
    assert assign_res.status_code == 201

    # Now both Sharma and Menon can access Patient 360°
    assert client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=sharma_hdr).status_code == 200
    assert client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=menon_hdr).status_code == 200


def test_scenario_06_unauthorized_physician_denied_backend_access_403(his_env):
    client, _, auth_headers, _ = his_env
    sharma_hdr = auth_headers("dr.sharma")
    menon_hdr = auth_headers("dr.menon")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=sharma_hdr,
        json={
            "name": "Private Assigned Patient",
            "age": 50,
            "gender": "Male",
            "encounter_mode": "OPD",
            "reason_for_visit": "Palpitations",
            "chief_complaint": "Occasional skipped beats",
        },
    ).json()
    mrn = reg["patient"]["mrn"]

    # Unassigned Cardiologist B must receive 403 Forbidden from backend
    denied = client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=menon_hdr)
    assert denied.status_code == 403


def test_scenario_07_multi_encounter_chronological_ordering_and_trends(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    # Seeded synthetic patient MRN-SYN-3001 has multiple encounters & longitudinal metrics
    long_res = client.get("/api/v1/workspace/patients/MRN-SYN-3001/longitudinal?mode=complete", headers=headers)
    assert long_res.status_code == 200, long_res.text
    body = long_res.json()
    events = body["events"]
    assert len(events) >= 2
    dates = [ev["date"] for ev in events]
    assert dates == sorted(dates, reverse=True)
    for series in body["trends"].values():
        pt_dates = [pt["date"] for pt in series["points"]]
        assert pt_dates == sorted(pt_dates)


def test_scenario_08_lab_document_upload_populates_category_h(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Lab Extraction Patient",
            "age": 57,
            "gender": "Male",
            "encounter_mode": "IPD",
            "ward": "CCU",
            "bed": "CCU-07",
            "reason_for_visit": "NSTEMI biomarker check",
            "chief_complaint": "Chest discomfort",
        },
    ).json()
    mrn = reg["patient"]["mrn"]
    enc_id = reg["encounter"]["id"]

    lab_txt = (
        "CARDIAC BIOCHEMISTRY LABORATORY REPORT\n"
        "Date: 2026-10-12\n"
        "Troponin I: 2.4 ng/mL (High)\n"
        "Creatinine: 1.3 mg/dL\n"
        "Potassium: 4.4 mmol/L\n"
    ).encode("utf-8")

    up = client.post(
        f"/api/v1/encounters/{enc_id}/clinical-documents/upload",
        headers=headers,
        files={"file": ("cardiac_labs.txt", lab_txt, "text/plain")},
        data={"document_type": "lab_report", "clinical_department": "cardiology"},
    )
    assert up.status_code in (200, 201), up.text

    cats = client.get(f"/api/v1/workspace/patients/{mrn}/categories?encounter_id={enc_id}", headers=headers).json()
    lab_cat = next(c for c in cats if c["id"] == "laboratory_investigations")
    assert lab_cat["has_data"] is True
    assert lab_cat["fact_count"] >= 1


def test_scenario_09_category_summary_view_and_detailed_view_with_evidence(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    cats = client.get("/api/v1/workspace/patients/MRN-SYN-3001/categories", headers=headers)
    assert cats.status_code == 200
    populated = [c for c in cats.json() if c["has_data"] and len(c["detailed_records"]) > 0]
    assert len(populated) >= 2
    for sample in populated:
        assert isinstance(sample["summary_text"], str) and len(sample["summary_text"]) > 0
        rec = sample["detailed_records"][0]
        assert any(k in rec for k in ("original_text", "value", "content", "drug_name"))


def test_scenario_10_uci_heart_dataset_dry_run_and_import_codebook_safety(his_env):
    client, db, auth_headers, _ = his_env
    headers = auth_headers("admin.his")

    uci_csv = (
        "age,sex,cp,trestbps,chol,fbs,restecg,thalach,exang,oldpeak,slope,ca,thal,num\n"
        "63,1,1,145,233,1,2,150,0,2.3,3,0,6,0\n"
        "67,1,4,160,286,0,2,108,1,1.5,2,3,3,2\n"
    )

    dry = client.post(
        "/api/v1/imports/validate",
        headers=headers,
        json={
            "adapter_type": "uci_heart_csv",
            "dataset_name": "UCI Cleveland Heart Subset",
            "payload_text": uci_csv,
        },
    )
    assert dry.status_code == 200, dry.text
    assert dry.json()["is_dry_run"] is True
    assert dry.json()["records_imported"] == 2
    # Dry run must not persist PUBLIC_DATASET patients
    assert db.query(Patient).filter(Patient.data_source == "PUBLIC_DATASET").count() == 0

    imp = client.post(
        "/api/v1/imports",
        headers=headers,
        json={
            "adapter_type": "uci_heart_csv",
            "dataset_name": "UCI Cleveland Heart Subset",
            "payload_text": uci_csv,
        },
    )
    assert imp.status_code == 201, imp.text
    imp_body = imp.json()
    assert imp_body["records_imported"] == 2

    pub_patients = db.query(Patient).filter(Patient.data_source == "PUBLIC_DATASET").all()
    assert len(pub_patients) == 2

    # Inspect imported facts: must preserve UCI codes and NEVER fabricate verified diagnoses
    ov_cats = client.get(f"/api/v1/workspace/patients/{pub_patients[0].mrn}/categories", headers=headers).json()
    diag_cat = next(c for c in ov_cats if c["id"] == "diagnosis_assessment")
    assert diag_cat["has_data"] is False
    serialized = str(ov_cats)
    assert "code=6" in serialized

    # Re-importing identical rows skips duplicates safely
    re_imp = client.post(
        "/api/v1/imports",
        headers=headers,
        json={
            "adapter_type": "uci_heart_csv",
            "dataset_name": "UCI Cleveland Heart Subset",
            "payload_text": uci_csv,
        },
    )
    assert re_imp.status_code == 201
    assert re_imp.json()["records_skipped_duplicate"] == 2


def test_scenario_11_incomplete_record_missing_meds_and_procedures_transparency(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Sparse Documentation Patient",
            "age": 45,
            "gender": "Female",
            "encounter_mode": "OPD",
            "reason_for_visit": "Screening checkup",
            "chief_complaint": "Asymptomatic cardiac screening",
        },
    ).json()
    mrn = reg["patient"]["mrn"]
    enc_id = reg["encounter"]["id"]

    cats = client.get(f"/api/v1/workspace/patients/{mrn}/categories?encounter_id={enc_id}", headers=headers).json()
    med_cat = next(c for c in cats if c["id"] == "medications")
    proc_cat = next(c for c in cats if c["id"] == "procedures")

    assert med_cat["has_data"] is False
    assert med_cat["summary_text"] == "No information documented for the selected encounter."
    assert proc_cat["has_data"] is False
    assert proc_cat["summary_text"] == "No information documented for the selected encounter."


def test_scenario_12_strict_patient_isolation_zero_cross_patient_leakage(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    p_a = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Isolation Patient Alpha",
            "age": 52,
            "gender": "Male",
            "encounter_mode": "OPD",
            "reason_for_visit": "UniqueMarkerAlpha99123",
            "chief_complaint": "UniqueMarkerAlpha99123 symptom",
        },
    ).json()
    p_b = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Isolation Patient Beta",
            "age": 49,
            "gender": "Female",
            "encounter_mode": "OPD",
            "reason_for_visit": "Routine follow-up",
            "chief_complaint": "Mild fatigue",
        },
    ).json()

    client.post(
        f"/api/v1/encounters/{p_a['encounter']['id']}/notes",
        headers=headers,
        json={
            "template_type": "opd_consultation_note",
            "title": "Alpha Secret Finding",
            "content": "Patient Alpha has RareBiomarkerZX774 documented.",
            "finalize": True,
        },
    )

    hits_a = client.get(
        f"/api/v1/workspace/patients/{p_a['patient']['mrn']}/search?q=RareBiomarkerZX774",
        headers=headers,
    ).json()
    hits_b = client.get(
        f"/api/v1/workspace/patients/{p_b['patient']['mrn']}/search?q=RareBiomarkerZX774",
        headers=headers,
    ).json()

    assert len(hits_a) >= 1
    assert len(hits_b) == 0


def test_scenario_13_duplicate_registration_warning_409_and_explicit_override(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    payload = {
        "name": "Duplicate Guard Rao",
        "age": 60,
        "gender": "Male",
        "phone": "+919700998877",
        "encounter_mode": "OPD",
        "reason_for_visit": "Chest pain",
        "chief_complaint": "Exertional angina",
    }
    first = client.post("/api/v1/workspace/patients/register", headers=headers, json=payload)
    assert first.status_code == 201

    # Second attempt without override triggers 409 duplicate protection
    second = client.post("/api/v1/workspace/patients/register", headers=headers, json=payload)
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "POTENTIAL_DUPLICATE_PATIENT"

    # Explicit confirmation registers distinct patient cleanly
    override = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={**payload, "confirm_not_duplicate": True},
    )
    assert override.status_code == 201
    assert override.json()["patient"]["mrn"] != first.json()["patient"]["mrn"]


def test_scenario_14_ipd_discharge_workflow_preserves_admission_history(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Discharge Workflow Patient",
            "age": 66,
            "gender": "Male",
            "encounter_mode": "IPD",
            "ward": "CCU",
            "bed": "CCU-01",
            "reason_for_visit": "Heart failure stabilization",
            "chief_complaint": "Orthopnea",
        },
    ).json()
    enc_id = reg["encounter"]["id"]
    mrn = reg["patient"]["mrn"]

    client.post(
        f"/api/v1/encounters/{enc_id}/notes",
        headers=headers,
        json={
            "template_type": "daily_progress_note",
            "title": "Day 2 CCU Note",
            "content": "IV Furosemide diuresis 1.8L net negative; lungs clearer.",
            "finalize": True,
        },
    )

    dis = client.post(
        f"/api/v1/encounters/{enc_id}/discharge",
        headers=headers,
        json={
            "discharge_condition": "Hemodynamically stable, euvolemic",
            "discharge_advice": "Daily weight monitoring and low-sodium diet",
            "follow_up_date": "2026-12-15",
        },
    )
    assert dis.status_code == 200, dis.text
    assert dis.json()["clinical_status_code"] == "DISCHARGED"
    assert dis.json()["discharge_date"] is not None

    notes = client.get(f"/api/v1/encounters/{enc_id}/notes", headers=headers).json()
    assert len(notes) == 1
    assert "Furosemide" in notes[0]["content"]
    ov = client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=headers).json()
    assert ov["current_encounter"]["clinical_status_code"] == "DISCHARGED"


def test_scenario_15_post_discharge_opd_followup_retains_prior_ipd_access(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Continuity Care Patient",
            "age": 62,
            "gender": "Female",
            "encounter_mode": "IPD",
            "ward": "Cardiology Ward A",
            "bed": "CW-03",
            "reason_for_visit": "NSTEMI PCI",
            "chief_complaint": "Chest pain",
        },
    ).json()
    mrn = reg["patient"]["mrn"]
    ipd_id = reg["encounter"]["id"]

    client.post(
        f"/api/v1/encounters/{ipd_id}/discharge",
        headers=headers,
        json={"discharge_condition": "Stable post-DES to LAD"},
    )

    opd_fu = client.post(
        f"/api/v1/workspace/patients/{mrn}/encounters",
        headers=headers,
        json={
            "encounter_mode": "OPD",
            "visit_type": "Post-Discharge Follow-up",
            "reason_for_visit": "2-week post-PCI stent review",
            "chief_complaint": "No recurrent angina, tolerating DAPT well",
        },
    )
    assert opd_fu.status_code == 201

    ov = client.get(f"/api/v1/workspace/patients/{mrn}/overview", headers=headers).json()
    modes = [e["encounter_mode"] for e in ov["encounters"]]
    assert "IPD" in modes and "OPD" in modes


def test_scenario_16_database_session_close_and_reopen_persistence(tmp_path):
    db_file = tmp_path / "persisted_his.sqlite"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    s1 = SessionFactory()
    ensure_his_demo_seed(s1)
    p = Patient(mrn="MRN-PERSIST-01", name="Disk Persisted Patient", age=55, gender="Male", data_source="MANUAL_ENTRY")
    s1.add(p)
    s1.commit()
    s1.close()
    engine.dispose()

    # Reopen completely new engine & session
    engine2 = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    SessionFactory2 = sessionmaker(autocommit=False, autoflush=False, bind=engine2)
    s2 = SessionFactory2()
    reloaded = s2.query(Patient).filter_by(mrn="MRN-PERSIST-01").first()
    assert reloaded is not None
    assert reloaded.name == "Disk Persisted Patient"
    assert s2.query(Patient).count() >= 31
    s2.close()
    engine2.dispose()


def test_scenario_17_research_experiment_excludes_synthetic_demo_records(his_env):
    client, db, auth_headers, _ = his_env
    headers = auth_headers("res.kiran")

    syn_patient = db.query(Patient).filter(Patient.data_source == "SYNTHETIC").first()
    syn_enc = db.query(Encounter).filter(Encounter.patient_id == syn_patient.id).first()

    real_patient = Patient(
        mrn="MRN-RES-GOLD-1",
        name="Curated Research Subject",
        age=64,
        gender="Male",
        data_source="MANUAL_ENTRY",
    )
    db.add(real_patient)
    db.commit()
    db.refresh(real_patient)

    real_enc = Encounter(
        patient_id=real_patient.id,
        admission_date=date(2026, 10, 1),
        encounter_type="inpatient",
        clinical_status_code="DISCHARGED",
        department="cardiology",
        data_source="MANUAL_ENTRY",
    )
    db.add(real_enc)
    db.commit()
    db.refresh(real_enc)

    sum_syn = DischargeSummary(encounter_id=syn_enc.id, version=1, status="draft", summary_type="discharge")
    sum_real = DischargeSummary(encounter_id=real_enc.id, version=1, status="draft", summary_type="discharge")
    db.add_all([sum_syn, sum_real])
    db.commit()
    db.refresh(sum_syn)
    db.refresh(sum_real)

    c_syn = SummaryClaim(
        claim_id="CLM-SYN-TEST-1",
        summary_id=sum_syn.id,
        encounter_id=syn_enc.id,
        patient_id=syn_patient.id,
        section_name="hospital_course",
        claim_text="Synthetic LVEF was 45%.",
        claim_type="MEASUREMENT_VALUE",
        verification_status="SUPPORTED",
        confidence=0.95,
    )
    c_real = SummaryClaim(
        claim_id="CLM-REAL-TEST-1",
        summary_id=sum_real.id,
        encounter_id=real_enc.id,
        patient_id=real_patient.id,
        section_name="hospital_course",
        claim_text="Documented LVEF was 38%.",
        claim_type="MEASUREMENT_VALUE",
        verification_status="SUPPORTED",
        confidence=0.95,
    )
    db.add_all([c_syn, c_real])
    db.commit()
    db.refresh(c_syn)
    db.refresh(c_real)

    db.add_all([
        GoldStandardAnnotation(
            claim_id=c_syn.id,
            dataset_name="mixed_eval",
            dataset_split="test",
            gold_status="SUPPORTED",
            gold_error_type="NONE",
        ),
        GoldStandardAnnotation(
            claim_id=c_real.id,
            dataset_name="mixed_eval",
            dataset_split="test",
            gold_status="SUPPORTED",
            gold_error_type="NONE",
        ),
    ])
    db.commit()

    exp_res = client.post(
        "/api/v1/experiments",
        headers=headers,
        json={
            "name": "Non-Synthetic Clinical Benchmark",
            "dataset_version": "v3.2-curated",
            "dataset_split": "test",
            "generator_model": "gemini-2.5-flash",
            "generator_version": "v1",
            "verifier_model": "hybrid-factuality",
            "verifier_version": "v3.2",
            "prompt_version": "p1",
            "configuration_json": {"exclude_synthetic": True},
        },
    )
    assert exp_res.status_code == 201, exp_res.text
    # Only the 1 non-synthetic claim should be evaluated!
    assert exp_res.json()["total_claims_evaluated"] == 1


def test_scenario_18_manual_clinical_note_amendment_immutability_and_31_categories(his_env):
    client, _, auth_headers, _ = his_env
    headers = auth_headers("dr.sharma")

    reg = client.post(
        "/api/v1/workspace/patients/register",
        headers=headers,
        json={
            "name": "Amendment & Responsive Category Patient",
            "age": 58,
            "gender": "Female",
            "encounter_mode": "IPD",
            "ward": "CCU",
            "bed": "CCU-06",
            "reason_for_visit": "Atrial fibrillation rate control",
            "chief_complaint": "Palpitations",
        },
    ).json()
    enc_id = reg["encounter"]["id"]
    mrn = reg["patient"]["mrn"]

    n1 = client.post(
        f"/api/v1/encounters/{enc_id}/notes",
        headers=headers,
        json={
            "template_type": "cardiology_consultation_note",
            "title": "Initial Cardiology Consult",
            "content": "HR 132 bpm irregular; started Metoprolol 25 mg BD.",
            "finalize": True,
        },
    )
    assert n1.status_code == 201
    note1_id = n1.json()["id"]

    amend = client.post(
        f"/api/v1/notes/{note1_id}/amend",
        headers=headers,
        json={
            "content": "HR improved to 84 bpm; titrated Metoprolol Succinate 50 mg OD.",
            "amendment_reason": "Post-rate-control reassessment addendum",
        },
    )
    assert amend.status_code == 201, amend.text
    assert amend.json()["version"] == 2
    assert amend.json()["parent_note_id"] == note1_id

    all_notes = client.get(f"/api/v1/encounters/{enc_id}/notes", headers=headers).json()
    assert len(all_notes) == 2
    statuses = {n["version"]: n["note_status"] for n in all_notes}
    assert statuses[1] == "AMENDED"
    assert statuses[2] == "FINALIZED"

    # Verify all 31 grouped categories are returned for desktop & mobile category navigation
    cats = client.get(f"/api/v1/workspace/patients/{mrn}/categories?encounter_id={enc_id}", headers=headers).json()
    assert len(cats) == 31
    assert all("group" in c and "summary_text" in c and "detailed_records" in c for c in cats)
