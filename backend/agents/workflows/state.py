from typing import TypedDict, Optional, Any


class ExtractedItem(TypedDict, total=False):
    data_type: str
    data: dict[str, Any]
    confidence: float
    original_text_snippet: Optional[str]
    page_number: Optional[int]
    target_category: Optional[str]
    source_document_id: Optional[int]
    source_hospital: Optional[str]
    is_external: Optional[bool]
    acceptance_status: Optional[str]


class SummarySectionDraft(TypedDict, total=False):
    section_key: str
    section_title: str
    content: str
    sort_order: int
    flags: list[str]
    priority: str
    section_format: str
    auto_promoted: bool



class EvidenceLinkItem(TypedDict):
    section_key: str
    sentence_index: int
    source_document_id: int
    page_number: Optional[int]
    source_text: str
    confidence: float


class QualityFlag(TypedDict):
    category: str
    message: str
    severity: str  # "warning" | "critical" | "info"


class DischargeWorkflowState(TypedDict):
    # Inputs
    raw_texts: list[str]
    document_ids: list[int]
    patient_mrn: str
    encounter_id: int
    patient_demographics: dict[str, Any]
    previous_medications: list[dict[str, Any]]

    # PII Handling
    pii_map: dict[str, str]
    sanitized_texts: list[str]

    # Node 2: Classification
    document_types: list[str]

    # Node 3: Clinical Extraction
    extracted_data: list[ExtractedItem]
    extraction_confidence: dict[str, float]

    # Node 4: Medication Reconciliation
    medication_diff: dict[str, Any]
    discharge_medications: list[dict[str, Any]]

    # Node 5: Timeline
    timeline: list[dict[str, Any]]

    # Node 6: Risk Scores
    risk_scores: dict[str, Any]

    # Node 7: Summary Draft
    summary_sections: list[SummarySectionDraft]

    # Node 8: Evidence Links
    evidence_links: list[EvidenceLinkItem]

    # Node 9: Quality Checks
    flags: list[QualityFlag]
    quality_score: float

    # Metadata & Tracking
    llm_calls: int
    total_tokens: int
    processing_time_seconds: float
    errors: list[str]
