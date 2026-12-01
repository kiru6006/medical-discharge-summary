"""
End-to-End Factuality Verification, Longitudinal Delta Checking, Omission Detection,
and Controlled Hallucination Benchmark (Proposed Hybrid vs Baseline) tests.
"""

from datetime import date
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.db import Patient, Encounter, Document, DischargeSummary, SummarySection
from app.verification.models import SummaryClaim, GoldStandardAnnotation
from app.verification.metrics import compute_cer, compute_wer, compute_cohens_kappa


@pytest.fixture
def verify_env():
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

    patient = Patient(mrn="MRN-VER-001", name="Synthetic Eval Patient", age=64, gender="Male")
    db.add(patient)
    db.commit()
    db.refresh(patient)

    enc = Encounter(patient_id=patient.id, admission_date=date(2026, 2, 15), encounter_type="inpatient")
    db.add(enc)
    db.commit()
    db.refresh(enc)

    # Authoritative source documents across longitudinal dates
    doc1 = Document(
        encounter_id=enc.id,
        file_name="Echo_2025.pdf",
        file_path="data/documents/Echo_2025.pdf",
        file_type="pdf",
        file_size_bytes=500,
        document_date=date(2025, 1, 10),
        clinical_event_date=date(2025, 1, 10),
        raw_text="2D Echocardiogram (2025-01-10): LVEF = 55%.\nCoronary Angiogram (2024-04-12): PCI to LAD.",
        extraction_status="completed",
        processing_status="READY_FOR_REVIEW",
    )
    doc2 = Document(
        encounter_id=enc.id,
        file_name="Echo_Labs_2026.pdf",
        file_path="data/documents/Echo_Labs_2026.pdf",
        file_type="pdf",
        file_size_bytes=600,
        document_date=date(2026, 2, 15),
        clinical_event_date=date(2026, 2, 15),
        raw_text=(
            "2D Echocardiogram (2026-02-15): LVEF = 42%.\n"
            "Lipid Profile: LDL = 138 mg/dL.\n"
            "Serum Potassium: 5.8 mmol/L.\n"
            "Rx: Atorvastatin 40 mg OD continued.\n"
            "Plan for repeat coronary angiogram.\n"
        ),
        extraction_status="completed",
        processing_status="READY_FOR_REVIEW",
    )
    db.add_all([doc1, doc2])
    db.commit()

    # Summary under evaluation with known supported claims + controlled hallucinations + omission of Potassium
    summary = DischargeSummary(encounter_id=enc.id, status="draft", version=1)
    db.add(summary)
    db.commit()
    db.refresh(summary)

    sec = SummarySection(
        summary_id=summary.id,
        section_key="diagnostic_findings",
        section_title="Diagnostic Findings",
        sort_order=1,
        content=(
            "LVEF is 42% on the latest echocardiogram. "
            "LDL is 118 mg/dL. "
            "Patient underwent CABG in 2024. "
            "LVEF improved from 42% to 55%. "
            "Atorvastatin 20 mg OD was prescribed."
        ),
    )
    db.add(sec)
    db.commit()

    yield TestClient(app), db, patient, enc, summary

    db.close()
    app.dependency_overrides.clear()


def test_end_to_end_verification_hallucinations_temporal_and_omissions(verify_env):
    client, db, _, _, summary = verify_env

    res = client.post(f"/api/v1/summaries/{summary.id}/verify")
    assert res.status_code == 200
    data = res.json()

    assert data["total_claims"] >= 5
    assert data["supported_claims"] >= 1
    assert data["contradicted_claims"] >= 3  # LDL 118 vs 138, LVEF reversed trend, Atorvastatin 20 vs 40, CABG vs PCI

    claims = client.get(f"/api/v1/summaries/{summary.id}/claims").json()
    by_text = {c["claim_text"]: c for c in claims}

    # Supported exact numerical LVEF 42%
    c_lvef = next(v for k, v in by_text.items() if "LVEF is 42%" in k)
    assert c_lvef["verification_status"] == "SUPPORTED"
    assert len(c_lvef["evidences"]) >= 1

    # H3 Numerical Hallucination: LDL 118 vs 138
    c_ldl = next(v for k, v in by_text.items() if "LDL is 118" in k)
    assert c_ldl["verification_status"] == "CONTRADICTED"
    assert c_ldl["error_type"] == "H3_NUMERICAL"

    # H5 Temporal / Longitudinal Reversal: LVEF improved 42% -> 55% (actually declined 55% -> 42%)
    c_temp = next(v for k, v in by_text.items() if "improved from 42% to 55%" in k)
    assert c_temp["verification_status"] == "CONTRADICTED"
    assert c_temp["error_type"] == "H5_TEMPORAL"
    assert c_temp["temporal_analysis"]["actual_delta"] == -13.0

    # H4 Medication Dose Hallucination: Atorvastatin 20 mg vs 40 mg
    c_med = next(v for k, v in by_text.items() if "Atorvastatin 20 mg" in k)
    assert c_med["verification_status"] == "CONTRADICTED"
    assert c_med["error_type"] == "H4_MEDICATION"

    # Critical Omission Detection: Potassium 5.8 mmol/L documented in source, omitted from summary
    omission_keys = [o["fact_key"] for o in data["omissions"]]
    assert "potassium" in omission_keys


def test_controlled_experiment_proposed_outperforms_baseline(verify_env):
    client, db, _, _, summary = verify_env
    client.post(f"/api/v1/summaries/{summary.id}/verify")

    # Attach gold-standard annotations to the extracted claims
    claims = db.query(SummaryClaim).filter_by(summary_id=summary.id).all()
    for c in claims:
        if "LVEF is 42%" in c.claim_text:
            g_status, g_err = "SUPPORTED", "NONE"
        elif "LDL is 118" in c.claim_text:
            g_status, g_err = "CONTRADICTED", "H3_NUMERICAL"
        elif "improved from 42% to 55%" in c.claim_text:
            g_status, g_err = "CONTRADICTED", "H5_TEMPORAL"
        elif "Atorvastatin 20 mg" in c.claim_text:
            g_status, g_err = "CONTRADICTED", "H4_MEDICATION"
        else:
            g_status, g_err = "CONTRADICTED", "H2_CONTRADICTED"

        db.add(GoldStandardAnnotation(
            claim_id=c.id,
            dataset_name="controlled_cardio_v1",
            dataset_split="test",
            gold_status=g_status,
            gold_error_type=g_err,
            criticality="HIGH",
            is_injected_perturbation=(g_status != "SUPPORTED"),
        ))
    db.commit()

    exp_res = client.post(
        "/api/v1/experiments",
        json={
            "name": "Controlled Perturbation Benchmark",
            "dataset_version": "controlled_cardio_v1",
            "dataset_split": "test",
            "generator_model": "claude-3-5-sonnet",
            "generator_version": "v2.5",
            "verifier_model": "hybrid-v1",
            "verifier_version": "v1.0",
            "prompt_version": "CLAIM_VERIFIER_V1",
        },
    )
    assert exp_res.status_code == 201
    exp = exp_res.json()
    metrics = exp["summary_metrics_json"]
    assert metrics["proposed"]["hallucination_f1"] == 1.0
    assert metrics["proposed"]["hallucination_f1"] > metrics["baseline"]["hallucination_f1"]
    assert metrics["delta_f1"] > 0


def test_metrics_helpers():
    assert compute_cer("LVEF 45%", "LVEF 65%") == 0.125
    assert compute_wer("chest pain present", "chest pain absent") == round(1 / 3, 4)
    k = compute_cohens_kappa([("SUPPORTED", "SUPPORTED"), ("CONTRADICTED", "CONTRADICTED"), ("SUPPORTED", "CONTRADICTED")])
    assert k["agreement_rate"] == round(2 / 3, 4)
