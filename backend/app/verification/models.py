from datetime import datetime
from typing import Optional, Any
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, JSON,
    ForeignKey, Index, func, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.db import BaseModel


class SummaryClaim(BaseModel):
    """
    Atomic clinical claim extracted from an AI-generated cardiology summary.
    Acts as the primary unit of factuality verification.
    """
    __tablename__ = "summary_claims"

    claim_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    summary_id: Mapped[int] = mapped_column(Integer, ForeignKey("discharge_summaries.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), index=True)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    
    section_name: Mapped[str] = mapped_column(String(100), index=True)
    claim_text: Mapped[str] = mapped_column(Text)
    
    # Claim Classification
    # DEMOGRAPHIC | DIAGNOSIS | SYMPTOM | MEDICATION | PROCEDURE | LAB_RESULT |
    # ECHOCARDIOGRAM | ECG | CATHETERIZATION | VITAL | COMORBIDITY | TEMPORAL_EVENT |
    # CLINICAL_STATUS | OTHER
    claim_type: Mapped[str] = mapped_column(String(50), index=True)
    
    # Source status: GENERATED | MODIFIED | DOCTOR_ADDED
    source_status: Mapped[str] = mapped_column(String(50), default="GENERATED")
    
    # Verification Status:
    # PENDING | SUPPORTED | PARTIALLY_SUPPORTED | UNSUPPORTED | CONTRADICTED |
    # TEMPORALLY_INCONSISTENT | UNVERIFIABLE
    verification_status: Mapped[str] = mapped_column(String(50), default="PENDING", index=True)
    
    # Taxonomy: NONE | H1_UNSUPPORTED | H2_CONTRADICTED | H3_NUMERICAL |
    # H4_MEDICATION | H5_TEMPORAL | H6_ENTITY | H7_COMPOSITE | H8_CRITICAL
    error_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    # CRITICAL | HIGH | MEDIUM | LOW
    
    verifier_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Doctor / Human Review
    doctor_reviewed: Mapped[bool] = mapped_column(Boolean, default=False)
    doctor_review_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    doctor_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    summary: Mapped["DischargeSummary"] = relationship("DischargeSummary", backref="claims")
    evidences: Mapped[list["ClaimEvidence"]] = relationship(
        "ClaimEvidence", back_populates="claim", cascade="all, delete-orphan"
    )
    verification_results: Mapped[list["VerificationResult"]] = relationship(
        "VerificationResult", back_populates="claim", cascade="all, delete-orphan"
    )
    gold_standard: Mapped[Optional["GoldStandardAnnotation"]] = relationship(
        "GoldStandardAnnotation", back_populates="claim", uselist=False, cascade="all, delete-orphan"
    )


class ClaimEvidence(BaseModel):
    """
    Source document evidence independently retrieved to verify or refute a SummaryClaim.
    """
    __tablename__ = "claim_evidences"

    evidence_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("summary_claims.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)
    
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_text: Mapped[str] = mapped_column(Text)
    
    # Coordinates / Visual grounding
    bounding_box: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Match Type:
    # EXACT_NUMERICAL | NORMALIZED_TEXT | SEMANTIC_EMBEDDING | TABLE_CELL | DOCTOR_CONFIRMED
    match_type: Mapped[str] = mapped_column(String(50), default="NORMALIZED_TEXT")
    retrieval_score: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_rank: Mapped[int] = mapped_column(Integer, default=1)
    is_contradictory: Mapped[bool] = mapped_column(Boolean, default=False)
    
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    claim: Mapped["SummaryClaim"] = relationship("SummaryClaim", back_populates="evidences")
    document: Mapped[Optional["Document"]] = relationship("Document", backref="claim_evidences")


class VerificationResult(BaseModel):
    """
    Detailed audit and diagnostic output from an execution of a verifier on a SummaryClaim.
    Supports both Proposed Hybrid Verifier and Baseline LLM-as-Judge verifier runs.
    """
    __tablename__ = "verification_results"

    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("summary_claims.id", ondelete="CASCADE"), index=True)
    
    # Verifier Type: PROPOSED_HYBRID | BASELINE_LLM_JUDGE | DETERMINISTIC_ONLY | SEMANTIC_ONLY | DOCTOR_MANUAL
    verifier_type: Mapped[str] = mapped_column(String(50), index=True)
    verifier_version: Mapped[str] = mapped_column(String(100))
    
    # Verification output
    status: Mapped[str] = mapped_column(String(50), index=True)
    error_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    reasoning: Mapped[str] = mapped_column(Text)
    
    # Multi-tier reasoning logs
    level_1_deterministic_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    level_2_semantic_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    level_3_llm_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    temporal_analysis_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Execution telemetry
    model_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    prompt_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    execution_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    token_cost: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    claim: Mapped["SummaryClaim"] = relationship("SummaryClaim", back_populates="verification_results")


class Experiment(BaseModel):
    """
    A scientific evaluation experiment run comparing verifier models against a benchmark dataset.
    """
    __tablename__ = "verification_experiments"

    experiment_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    dataset_version: Mapped[str] = mapped_column(String(100), index=True)
    dataset_split: Mapped[str] = mapped_column(String(50), default="test")
    
    generator_model: Mapped[str] = mapped_column(String(100))
    generator_version: Mapped[str] = mapped_column(String(100))
    
    verifier_model: Mapped[str] = mapped_column(String(100))
    verifier_version: Mapped[str] = mapped_column(String(100))
    
    baseline_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    baseline_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    prompt_version: Mapped[str] = mapped_column(String(100))
    configuration_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    status: Mapped[str] = mapped_column(String(50), default="created", index=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Summary Metrics (Precision, Recall, F1, Hallucination Detection Rate, etc.)
    summary_metrics_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    results: Mapped[list["ExperimentResult"]] = relationship(
        "ExperimentResult", back_populates="experiment", cascade="all, delete-orphan"
    )


class ExperimentResult(BaseModel):
    """
    Claim-level prediction result within a specific Experiment.
    """
    __tablename__ = "experiment_results"

    experiment_id: Mapped[int] = mapped_column(Integer, ForeignKey("verification_experiments.id", ondelete="CASCADE"), index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("summary_claims.id", ondelete="CASCADE"), index=True)
    gold_annotation_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("gold_standard_annotations.id", ondelete="SET NULL"), nullable=True)
    
    verifier_type: Mapped[str] = mapped_column(String(50)) # PROPOSED_HYBRID vs BASELINE_LLM_JUDGE
    predicted_status: Mapped[str] = mapped_column(String(50))
    predicted_error_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    gold_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    gold_error_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    is_hallucination_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, default=False)
    is_false_negative: Mapped[bool] = mapped_column(Boolean, default=False)
    
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    experiment: Mapped["Experiment"] = relationship("Experiment", back_populates="results")
    claim: Mapped["SummaryClaim"] = relationship("SummaryClaim", backref="experiment_results")
    gold_annotation: Mapped[Optional["GoldStandardAnnotation"]] = relationship("GoldStandardAnnotation")


class GoldStandardAnnotation(BaseModel):
    """
    Expert human-annotated or controlled-perturbation ground truth for a SummaryClaim.
    """
    __tablename__ = "gold_standard_annotations"

    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("summary_claims.id", ondelete="CASCADE"), unique=True, index=True)
    dataset_name: Mapped[str] = mapped_column(String(100), index=True)
    dataset_split: Mapped[str] = mapped_column(String(50), default="test", index=True)
    
    gold_status: Mapped[str] = mapped_column(String(50))
    gold_error_type: Mapped[str] = mapped_column(String(50), default="NONE")
    criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    
    # Synthetic Perturbation metadata
    is_injected_perturbation: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    perturbation_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    original_unperturbed_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Supporting Gold Evidence
    evidence_document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    evidence_page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    evidence_quote: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    annotator_id: Mapped[str] = mapped_column(String(100), default="expert_cardiologist_1")
    clinical_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    claim: Mapped["SummaryClaim"] = relationship("SummaryClaim", back_populates="gold_standard")
    evidence_document: Mapped[Optional["Document"]] = relationship("Document", backref="gold_annotations")
