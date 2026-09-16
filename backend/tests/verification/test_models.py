import pytest
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.db import Patient, Encounter, Document, DischargeSummary, SummarySection
from app.verification.models import (
    SummaryClaim,
    ClaimEvidence,
    VerificationResult,
    Experiment,
    ExperimentResult,
    GoldStandardAnnotation,
)
from app.verification.schemas import (
    ClaimType,
    VerificationStatus,
    HallucinationErrorType,
    CriticalityLevel,
    SummaryClaimResponse,
    SummaryVerificationOverview,
)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_create_summary_claim(db_session):
    # 1. Create Patient, Encounter, and Summary
    patient = Patient(mrn="MRN-TEST-001", name="Rajesh Kumar", age=58, gender="Male")
    db_session.add(patient)
    db_session.commit()

    encounter = Encounter(patient_id=patient.id, admission_date=date(2026, 2, 10), encounter_type="inpatient")
    db_session.add(encounter)
    db_session.commit()

    summary = DischargeSummary(encounter_id=encounter.id, status="draft", version=1)
    db_session.add(summary)
    db_session.commit()

    # 2. Create SummaryClaim
    claim = SummaryClaim(
        claim_id="CLM-001",
        summary_id=summary.id,
        encounter_id=encounter.id,
        patient_id=patient.id,
        section_name="diagnostic_findings",
        claim_text="LVEF was 42% on the latest echocardiogram.",
        claim_type=ClaimType.ECHOCARDIOGRAM.value,
        verification_status=VerificationStatus.SUPPORTED.value,
        error_type=HallucinationErrorType.NONE.value,
        confidence=0.98,
        criticality=CriticalityLevel.HIGH.value,
        verifier_version="v1.0-hybrid",
        verified_at=datetime.utcnow()
    )
    db_session.add(claim)
    db_session.commit()

    # 3. Assertions
    retrieved = db_session.query(SummaryClaim).filter_by(claim_id="CLM-001").first()
    assert retrieved is not None
    assert retrieved.claim_text == "LVEF was 42% on the latest echocardiogram."
    assert retrieved.claim_type == "ECHOCARDIOGRAM"
    assert retrieved.verification_status == "SUPPORTED"
    assert retrieved.confidence == 0.98


def test_claim_evidence_relationship(db_session):
    patient = Patient(mrn="MRN-TEST-002", name="Priya Sharma", age=62, gender="Female")
    db_session.add(patient)
    db_session.commit()

    encounter = Encounter(patient_id=patient.id, admission_date=date(2026, 2, 12))
    db_session.add(encounter)
    db_session.commit()

    document = Document(
        encounter_id=encounter.id,
        file_name="Echo_Report.pdf",
        file_path="/tmp/echo.pdf",
        file_type="pdf",
        file_size_bytes=1024
    )
    db_session.add(document)
    db_session.commit()

    summary = DischargeSummary(encounter_id=encounter.id, status="draft", version=1)
    db_session.add(summary)
    db_session.commit()

    claim = SummaryClaim(
        claim_id="CLM-002",
        summary_id=summary.id,
        encounter_id=encounter.id,
        patient_id=patient.id,
        section_name="diagnostic_findings",
        claim_text="LVEF is 42%",
        claim_type="ECHOCARDIOGRAM",
        verification_status="SUPPORTED"
    )
    db_session.add(claim)
    db_session.commit()

    evidence = ClaimEvidence(
        evidence_id="EV-001",
        claim_id=claim.id,
        document_id=document.id,
        page_number=2,
        source_text="Echocardiogram: LVEF measured at 42% by Simpson biplane method.",
        match_type="EXACT_NUMERICAL",
        retrieval_score=0.99,
        evidence_rank=1
    )
    db_session.add(evidence)
    db_session.commit()

    retrieved_claim = db_session.query(SummaryClaim).filter_by(claim_id="CLM-002").first()
    assert len(retrieved_claim.evidences) == 1
    assert retrieved_claim.evidences[0].page_number == 2
    assert "Simpson biplane" in retrieved_claim.evidences[0].source_text


def test_verification_result_and_multi_tier_json(db_session):
    patient = Patient(mrn="MRN-TEST-003", name="Amit Patel", age=50, gender="Male")
    db_session.add(patient)
    db_session.commit()

    encounter = Encounter(patient_id=patient.id, admission_date=date(2026, 2, 15))
    db_session.add(encounter)
    db_session.commit()

    summary = DischargeSummary(encounter_id=encounter.id, status="draft", version=1)
    db_session.add(summary)
    db_session.commit()

    claim = SummaryClaim(
        claim_id="CLM-003",
        summary_id=summary.id,
        encounter_id=encounter.id,
        patient_id=patient.id,
        section_name="discharge_medications",
        claim_text="Patient prescribed Ticagrelor 90mg BD.",
        claim_type="MEDICATION",
        verification_status="SUPPORTED"
    )
    db_session.add(claim)
    db_session.commit()

    result = VerificationResult(
        claim_id=claim.id,
        verifier_type="PROPOSED_HYBRID",
        verifier_version="v1.0-hybrid",
        status="SUPPORTED",
        confidence=0.96,
        reasoning="Exact medication name and dosage matched on Prescription page 1.",
        level_1_deterministic_result={"name_match": True, "dosage_match": True, "frequency_match": True},
        level_2_semantic_result={"similarity_score": 0.98},
        model_name="deterministic_plus_claude_3_5",
        execution_time_ms=45.2,
        token_cost=0
    )
    db_session.add(result)
    db_session.commit()

    retrieved_result = db_session.query(VerificationResult).filter_by(claim_id=claim.id).first()
    assert retrieved_result is not None
    assert retrieved_result.level_1_deterministic_result["dosage_match"] is True
    assert retrieved_result.token_cost == 0


def test_gold_standard_annotation_and_experiment(db_session):
    patient = Patient(mrn="MRN-TEST-004", name="Sunita Rao", age=65, gender="Female")
    db_session.add(patient)
    db_session.commit()

    encounter = Encounter(patient_id=patient.id, admission_date=date(2026, 2, 18))
    db_session.add(encounter)
    db_session.commit()

    summary = DischargeSummary(encounter_id=encounter.id, status="draft", version=1)
    db_session.add(summary)
    db_session.commit()

    claim = SummaryClaim(
        claim_id="CLM-004",
        summary_id=summary.id,
        encounter_id=encounter.id,
        patient_id=patient.id,
        section_name="hospital_course",
        claim_text="Patient underwent CABG in 2024.",
        claim_type="PROCEDURE",
        verification_status="CONTRADICTED",
        error_type="H2_CONTRADICTED"
    )
    db_session.add(claim)
    db_session.commit()

    # Add Gold Standard Annotation with controlled perturbation
    gold = GoldStandardAnnotation(
        claim_id=claim.id,
        dataset_name="cardio_msc_eval_v1",
        dataset_split="test",
        gold_status="CONTRADICTED",
        gold_error_type="H2_CONTRADICTED",
        criticality="CRITICAL",
        is_injected_perturbation=True,
        perturbation_type="PROCEDURE_SWAP",
        original_unperturbed_text="Patient underwent PCI in 2024.",
        annotator_id="cardiologist_senior_evaluator"
    )
    db_session.add(gold)
    db_session.commit()

    # Create Experiment and record ExperimentResult
    experiment = Experiment(
        experiment_id="EXP-001",
        name="Hybrid Verifier vs Baseline Evaluation",
        dataset_version="cardio_msc_eval_v1",
        dataset_split="test",
        generator_model="claude-3-5-sonnet",
        generator_version="v2.5",
        verifier_model="hybrid-engine-v1",
        verifier_version="v1.0",
        baseline_model="gpt-4o-judge",
        baseline_version="v1.0",
        prompt_version="CLAIM_VERIFIER_V1",
        status="completed",
        summary_metrics_json={"precision": 0.98, "recall": 0.96, "f1": 0.97}
    )
    db_session.add(experiment)
    db_session.commit()

    exp_result = ExperimentResult(
        experiment_id=experiment.id,
        claim_id=claim.id,
        gold_annotation_id=gold.id,
        verifier_type="PROPOSED_HYBRID",
        predicted_status="CONTRADICTED",
        predicted_error_type="H2_CONTRADICTED",
        gold_status="CONTRADICTED",
        gold_error_type="H2_CONTRADICTED",
        is_correct=True,
        is_hallucination_detected=True,
        is_false_positive=False,
        is_false_negative=False,
        confidence=0.99
    )
    db_session.add(exp_result)
    db_session.commit()

    retrieved_exp = db_session.query(Experiment).filter_by(experiment_id="EXP-001").first()
    assert len(retrieved_exp.results) == 1
    assert retrieved_exp.results[0].is_correct is True
    assert retrieved_exp.results[0].is_hallucination_detected is True


def test_pydantic_schema_validation():
    # Test valid SummaryClaimResponse serialization
    claim_dict = {
        "id": 1,
        "claim_id": "CLM-101",
        "summary_id": 10,
        "encounter_id": 5,
        "patient_id": 2,
        "section_name": "diagnostic_findings",
        "claim_text": "Serum potassium was 4.2 mmol/L.",
        "claim_type": ClaimType.LAB_RESULT,
        "verification_status": VerificationStatus.SUPPORTED,
        "error_type": HallucinationErrorType.NONE,
        "confidence": 0.99,
        "criticality": CriticalityLevel.LOW,
        "source_status": "GENERATED",
        "doctor_reviewed": False,
        "created_at": datetime.utcnow(),
        "evidences": []
    }
    schema = SummaryClaimResponse(**claim_dict)
    assert schema.claim_id == "CLM-101"
    assert schema.verification_status == VerificationStatus.SUPPORTED
