from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field


class ClaimType(str, Enum):
    DEMOGRAPHIC = "DEMOGRAPHIC"
    DIAGNOSIS = "DIAGNOSIS"
    SYMPTOM = "SYMPTOM"
    MEDICATION = "MEDICATION"
    PROCEDURE = "PROCEDURE"
    LAB_RESULT = "LAB_RESULT"
    ECHOCARDIOGRAM = "ECHOCARDIOGRAM"
    ECG = "ECG"
    CATHETERIZATION = "CATHETERIZATION"
    VITAL = "VITAL"
    COMORBIDITY = "COMORBIDITY"
    TEMPORAL_EVENT = "TEMPORAL_EVENT"
    CLINICAL_STATUS = "CLINICAL_STATUS"
    OTHER = "OTHER"


class VerificationStatus(str, Enum):
    PENDING = "PENDING"
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    TEMPORALLY_INCONSISTENT = "TEMPORALLY_INCONSISTENT"
    UNVERIFIABLE = "UNVERIFIABLE"


class HallucinationErrorType(str, Enum):
    NONE = "NONE"
    H1_UNSUPPORTED = "H1_UNSUPPORTED"
    H2_CONTRADICTED = "H2_CONTRADICTED"
    H3_NUMERICAL = "H3_NUMERICAL"
    H4_MEDICATION = "H4_MEDICATION"
    H5_TEMPORAL = "H5_TEMPORAL"
    H6_ENTITY = "H6_ENTITY"
    H7_COMPOSITE = "H7_COMPOSITE"
    H8_CRITICAL = "H8_CRITICAL"


class CriticalityLevel(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class MatchType(str, Enum):
    EXACT_NUMERICAL = "EXACT_NUMERICAL"
    NORMALIZED_TEXT = "NORMALIZED_TEXT"
    SEMANTIC_EMBEDDING = "SEMANTIC_EMBEDDING"
    TABLE_CELL = "TABLE_CELL"
    DOCTOR_CONFIRMED = "DOCTOR_CONFIRMED"


class VerifierType(str, Enum):
    PROPOSED_HYBRID = "PROPOSED_HYBRID"
    BASELINE_LLM_JUDGE = "BASELINE_LLM_JUDGE"
    DETERMINISTIC_ONLY = "DETERMINISTIC_ONLY"
    SEMANTIC_ONLY = "SEMANTIC_ONLY"
    DOCTOR_MANUAL = "DOCTOR_MANUAL"


class DatasetSplit(str, Enum):
    DEVELOPMENT = "development"
    VALIDATION = "validation"
    TEST = "test"
    ALL = "all"


class ExperimentStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================================
# CLAIM SCHEMAS
# ============================================================================

class ClaimEvidenceBase(BaseModel):
    document_id: Optional[int] = None
    page_number: Optional[int] = None
    source_text: str
    bounding_box: Optional[dict[str, Any]] = None
    match_type: MatchType = MatchType.NORMALIZED_TEXT
    retrieval_score: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_rank: int = 1
    is_contradictory: bool = False
    metadata_json: Optional[dict[str, Any]] = None


class ClaimEvidenceCreate(ClaimEvidenceBase):
    claim_id: int
    evidence_id: Optional[str] = None


class ClaimEvidenceResponse(ClaimEvidenceBase):
    id: int
    evidence_id: str
    claim_id: int
    created_at: datetime
    document_title: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class SummaryClaimBase(BaseModel):
    claim_text: str
    claim_type: ClaimType
    section_name: str
    criticality: CriticalityLevel = CriticalityLevel.MEDIUM
    source_status: str = "GENERATED"


class SummaryClaimCreate(SummaryClaimBase):
    claim_id: Optional[str] = None
    summary_id: int
    encounter_id: int
    patient_id: int


class SummaryClaimReviewRequest(BaseModel):
    doctor_review_status: str # CONFIRMED_SUPPORTED | CONFIRMED_HALLUCINATION | OVERRIDDEN
    doctor_notes: Optional[str] = None
    override_status: Optional[VerificationStatus] = None
    override_error_type: Optional[HallucinationErrorType] = None


class SummaryClaimResponse(SummaryClaimBase):
    id: int
    claim_id: str
    summary_id: int
    encounter_id: int
    patient_id: int
    verification_status: VerificationStatus
    error_type: Optional[HallucinationErrorType] = None
    confidence: float = 0.0
    verifier_version: Optional[str] = None
    verified_at: Optional[datetime] = None
    doctor_reviewed: bool = False
    doctor_review_status: Optional[str] = None
    doctor_notes: Optional[str] = None
    created_at: datetime
    
    evidences: list[ClaimEvidenceResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# VERIFICATION RESULT SCHEMAS
# ============================================================================

class VerificationResultBase(BaseModel):
    verifier_type: VerifierType
    verifier_version: str
    status: VerificationStatus
    error_type: Optional[HallucinationErrorType] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning: str
    level_1_deterministic_result: Optional[dict[str, Any]] = None
    level_2_semantic_result: Optional[dict[str, Any]] = None
    level_3_llm_result: Optional[dict[str, Any]] = None
    temporal_analysis_result: Optional[dict[str, Any]] = None
    model_name: Optional[str] = None
    prompt_version: Optional[str] = None
    execution_time_ms: Optional[float] = None
    token_cost: Optional[int] = None


class VerificationResultCreate(VerificationResultBase):
    claim_id: int


class VerificationResultResponse(VerificationResultBase):
    id: int
    claim_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# GOLD STANDARD ANNOTATION SCHEMAS
# ============================================================================

class GoldStandardAnnotationBase(BaseModel):
    dataset_name: str
    dataset_split: DatasetSplit = DatasetSplit.TEST
    gold_status: VerificationStatus
    gold_error_type: HallucinationErrorType = HallucinationErrorType.NONE
    criticality: CriticalityLevel = CriticalityLevel.MEDIUM
    is_injected_perturbation: bool = False
    perturbation_type: Optional[str] = None
    original_unperturbed_text: Optional[str] = None
    evidence_document_id: Optional[int] = None
    evidence_page_number: Optional[int] = None
    evidence_quote: Optional[str] = None
    annotator_id: str = "expert_cardiologist_1"
    clinical_notes: Optional[str] = None


class GoldStandardAnnotationCreate(GoldStandardAnnotationBase):
    claim_id: int


class GoldStandardAnnotationResponse(GoldStandardAnnotationBase):
    id: int
    claim_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# EXPERIMENT SCHEMAS
# ============================================================================

class ExperimentBase(BaseModel):
    name: str
    description: Optional[str] = None
    dataset_version: str
    dataset_split: DatasetSplit = DatasetSplit.TEST
    generator_model: str
    generator_version: str
    verifier_model: str
    verifier_version: str
    baseline_model: Optional[str] = None
    baseline_version: Optional[str] = None
    prompt_version: str
    configuration_json: Optional[dict[str, Any]] = None


class ExperimentCreate(ExperimentBase):
    experiment_id: Optional[str] = None


class ExperimentResultResponse(BaseModel):
    id: int
    experiment_id: int
    claim_id: int
    claim_text: Optional[str] = None
    claim_type: Optional[str] = None
    verifier_type: str
    predicted_status: str
    predicted_error_type: Optional[str] = None
    gold_status: Optional[str] = None
    gold_error_type: Optional[str] = None
    is_correct: bool
    is_hallucination_detected: bool
    is_false_positive: bool
    is_false_negative: bool
    confidence: float
    latency_ms: Optional[float] = None
    tokens_used: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ExperimentResponse(ExperimentBase):
    id: int
    experiment_id: str
    status: ExperimentStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    summary_metrics_json: Optional[dict[str, Any]] = None
    total_claims_evaluated: Optional[int] = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# AGGREGATE SUMMARY VERIFICATION REPORT
# ============================================================================

class SummaryVerificationOverview(BaseModel):
    summary_id: int
    total_claims: int
    supported_claims: int
    partially_supported_claims: int
    unsupported_claims: int
    contradicted_claims: int
    temporally_inconsistent_claims: int
    unverifiable_claims: int
    critical_errors_count: int
    overall_factuality_score: float = Field(ge=0.0, le=100.0) # Percentage of claims supported
    evidence_coverage_rate: float = Field(ge=0.0, le=100.0)
    verifier_version: str
    verified_at: Optional[datetime] = None
    claims_by_section: dict[str, list[SummaryClaimResponse]] = {}
    claims_by_error_type: dict[str, int] = {}
