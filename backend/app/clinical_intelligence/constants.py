"""
Clinical Document Intelligence — Configurable Taxonomies, Roles, Specialties,
Master Clinical Report Categories (A-W), Orthogonal Statuses, and Error Origins.
"""

from enum import Enum
from typing import Dict, List, Any

# ---------------------------------------------------------------------------
# Configurable Healthcare Professional Categories (Section 7)
# ---------------------------------------------------------------------------
PROFESSIONAL_ROLES: List[Dict[str, str]] = [
    {"code": "cardiologist", "label": "Cardiologist"},
    {"code": "emergency_physician", "label": "Emergency physician"},
    {"code": "general_physician", "label": "General physician"},
    {"code": "duty_doctor", "label": "Duty doctor"},
    {"code": "intensivist", "label": "Intensivist"},
    {"code": "cardiac_surgeon", "label": "Cardiac surgeon"},
    {"code": "consulting_specialist", "label": "Consulting specialist"},
    {"code": "registered_nurse", "label": "Registered nurse"},
    {"code": "laboratory_professional", "label": "Laboratory professional"},
    {"code": "radiologist", "label": "Radiologist"},
    {"code": "echocardiography_technician", "label": "Echocardiography technician"},
    {"code": "pharmacist", "label": "Pharmacist"},
    {"code": "dietitian", "label": "Dietitian"},
    {"code": "physiotherapist", "label": "Physiotherapist"},
    {"code": "rehabilitation_specialist", "label": "Rehabilitation specialist"},
    {"code": "discharge_coordinator", "label": "Discharge coordinator"},
    {"code": "other_authorized", "label": "Other authorized healthcare professional"},
]

MEDICAL_SPECIALTIES: List[Dict[str, str]] = [
    {"code": "cardiology", "label": "Cardiology"},
    {"code": "nephrology", "label": "Nephrology"},
    {"code": "endocrinology", "label": "Endocrinology"},
    {"code": "pulmonology", "label": "Pulmonology"},
    {"code": "neurology", "label": "Neurology"},
    {"code": "gastroenterology", "label": "Gastroenterology"},
    {"code": "internal_medicine", "label": "Internal medicine"},
    {"code": "anaesthesiology", "label": "Anaesthesiology"},
    {"code": "critical_care", "label": "Critical care"},
    {"code": "emergency_medicine", "label": "Emergency medicine"},
    {"code": "nursing", "label": "Nursing"},
    {"code": "nutrition", "label": "Clinical Nutrition & Dietetics"},
    {"code": "pharmacy", "label": "Clinical Pharmacy"},
    {"code": "physiotherapy", "label": "Physiotherapy & Rehabilitation"},
    {"code": "laboratory", "label": "Laboratory Medicine"},
    {"code": "radiology", "label": "Radiology & Imaging"},
]

# ---------------------------------------------------------------------------
# 14-State Document Processing Lifecycle (Section 11)
# ---------------------------------------------------------------------------
class ProcessingStatus(str, Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    CLASSIFYING = "CLASSIFYING"
    EXTRACTING = "EXTRACTING"
    STRUCTURING = "STRUCTURING"
    CATEGORIZING = "CATEGORIZING"
    SUMMARIZING = "SUMMARIZING"
    VERIFYING = "VERIFYING"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    UNDER_REVIEW = "UNDER_REVIEW"
    REVIEW_COMPLETED = "REVIEW_COMPLETED"
    PARTIALLY_PROCESSED = "PARTIALLY_PROCESSED"
    FAILED = "FAILED"
    QUARANTINED = "QUARANTINED"


class ProcessingStage(str, Enum):
    VALIDATE = "VALIDATE"
    PREPROCESS = "PREPROCESS"
    CLASSIFY = "CLASSIFY"
    EXTRACT_TEXT = "EXTRACT_TEXT"
    EXTRACT_TABLES = "EXTRACT_TABLES"
    EXTRACT_CHARTS = "EXTRACT_CHARTS"
    EXTRACT_ENTITIES = "EXTRACT_ENTITIES"
    NORMALIZE = "NORMALIZE"
    CATEGORIZE = "CATEGORIZE"
    SUMMARIZE = "SUMMARIZE"
    VERIFY = "VERIFY"


# ---------------------------------------------------------------------------
# Four Orthogonal Clinical Fact & Review Statuses (Section 22)
# ---------------------------------------------------------------------------
class ExtractionStatus(str, Enum):
    EXTRACTED = "EXTRACTED"
    PARTIALLY_EXTRACTED = "PARTIALLY_EXTRACTED"
    UNCERTAIN = "UNCERTAIN"
    EXTRACTION_FAILED = "EXTRACTION_FAILED"


class ClinicalEventStatus(str, Enum):
    HISTORICAL = "HISTORICAL"
    CURRENT = "CURRENT"
    SUSPECTED = "SUSPECTED"
    CONFIRMED = "CONFIRMED"
    PLANNED = "PLANNED"
    ORDERED = "ORDERED"
    PERFORMED = "PERFORMED"
    ADMINISTERED = "ADMINISTERED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    UNKNOWN = "UNKNOWN"


class NegationStatus(str, Enum):
    AFFIRMED = "AFFIRMED"
    NEGATED = "NEGATED"
    NOT_DOCUMENTED = "NOT_DOCUMENTED"


class UncertaintyStatus(str, Enum):
    CERTAIN = "CERTAIN"
    UNCERTAIN = "UNCERTAIN"
    ESTIMATED_FROM_CHART = "ESTIMATED_FROM_CHART"
    AMBIGUOUS = "AMBIGUOUS"


class EvidenceVerificationStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    TEMPORALLY_INCONSISTENT = "TEMPORALLY_INCONSISTENT"
    UNVERIFIABLE = "UNVERIFIABLE"


class HumanReviewStatus(str, Enum):
    NOT_REVIEWED = "NOT_REVIEWED"
    PENDING_REVIEW = "PENDING_REVIEW"
    UNDER_REVIEW = "UNDER_REVIEW"
    ACCEPTED = "ACCEPTED"
    CORRECTED = "CORRECTED"
    REJECTED = "REJECTED"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"
    RE_REVIEW_REQUIRED = "RE_REVIEW_REQUIRED"


class ReviewDecision(str, Enum):
    ACCEPT = "ACCEPT"
    CORRECT = "CORRECT"
    REJECT = "REJECT"
    MARK_UNCERTAIN = "MARK_UNCERTAIN"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"
    ASSIGN_SPECIALIST = "ASSIGN_SPECIALIST"
    ESCALATE = "ESCALATE"


# ---------------------------------------------------------------------------
# Error Origin Taxonomy (Section 25)
# ---------------------------------------------------------------------------
class ErrorOrigin(str, Enum):
    SOURCE_DOCUMENT_AMBIGUITY = "SOURCE_DOCUMENT_AMBIGUITY"
    OCR_ERROR = "OCR_ERROR"
    TABLE_EXTRACTION_ERROR = "TABLE_EXTRACTION_ERROR"
    CHART_EXTRACTION_ERROR = "CHART_EXTRACTION_ERROR"
    CLINICAL_ENTITY_EXTRACTION_ERROR = "CLINICAL_ENTITY_EXTRACTION_ERROR"
    NORMALIZATION_ERROR = "NORMALIZATION_ERROR"
    CLASSIFICATION_ERROR = "CLASSIFICATION_ERROR"
    PATIENT_ASSOCIATION_ERROR = "PATIENT_ASSOCIATION_ERROR"
    ENCOUNTER_ASSOCIATION_ERROR = "ENCOUNTER_ASSOCIATION_ERROR"
    TEMPORAL_ASSOCIATION_ERROR = "TEMPORAL_ASSOCIATION_ERROR"
    EVIDENCE_RETRIEVAL_ERROR = "EVIDENCE_RETRIEVAL_ERROR"
    SUMMARY_GENERATION_ERROR = "SUMMARY_GENERATION_ERROR"
    VERIFICATION_ERROR = "VERIFICATION_ERROR"
    UNDETERMINED = "UNDETERMINED"


# ---------------------------------------------------------------------------
# 23 Master Clinical Report Categories A-W + Responsibility Matrix (Sections 12 & 21)
# ---------------------------------------------------------------------------
MASTER_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "A": {
        "code": "A",
        "key": "patient_demographics",
        "title": "Patient Demographics",
        "primary_reviewer": "discharge_coordinator",
        "additional_reviewer": "duty_doctor",
        "critical": False,
    },
    "B": {
        "code": "B",
        "key": "emergency_presentation",
        "title": "Emergency Presentation",
        "primary_reviewer": "emergency_physician",
        "additional_reviewer": "cardiologist",
        "critical": True,
    },
    "C": {
        "code": "C",
        "key": "presenting_history",
        "title": "Presenting History",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "duty_doctor",
        "critical": False,
    },
    "D": {
        "code": "D",
        "key": "past_medical_surgical_history",
        "title": "Past Medical & Surgical History",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "general_physician",
        "critical": False,
    },
    "E": {
        "code": "E",
        "key": "risk_factors_social_history",
        "title": "Risk Factors & Social History",
        "primary_reviewer": "duty_doctor",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "F": {
        "code": "F",
        "key": "allergies_adverse_reactions",
        "title": "Allergies & Adverse Reactions",
        "primary_reviewer": "pharmacist",
        "additional_reviewer": "cardiologist",
        "critical": True,
    },
    "G": {
        "code": "G",
        "key": "vitals_observations",
        "title": "Vitals & Observations",
        "primary_reviewer": "registered_nurse",
        "additional_reviewer": "duty_doctor",
        "critical": False,
    },
    "H": {
        "code": "H",
        "key": "laboratory_investigations",
        "title": "Laboratory Investigations",
        "primary_reviewer": "laboratory_professional",
        "additional_reviewer": "cardiologist",
        "critical": True,
    },
    "I": {
        "code": "I",
        "key": "cardiology_investigations",
        "title": "Cardiology Investigations",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "echocardiography_technician",
        "critical": True,
    },
    "J": {
        "code": "J",
        "key": "imaging_investigations",
        "title": "Imaging Investigations",
        "primary_reviewer": "radiologist",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "K": {
        "code": "K",
        "key": "clinical_assessment_diagnosis",
        "title": "Clinical Assessment & Diagnosis",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "consulting_specialist",
        "critical": True,
    },
    "L": {
        "code": "L",
        "key": "medication_treatment",
        "title": "Medication & Treatment",
        "primary_reviewer": "pharmacist",
        "additional_reviewer": "cardiologist",
        "critical": True,
    },
    "M": {
        "code": "M",
        "key": "procedures_interventions",
        "title": "Procedures & Interventions",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "cardiac_surgeon",
        "critical": True,
    },
    "N": {
        "code": "N",
        "key": "nursing_assessment",
        "title": "Nursing Assessment",
        "primary_reviewer": "registered_nurse",
        "additional_reviewer": "duty_doctor",
        "critical": False,
    },
    "O": {
        "code": "O",
        "key": "nutrition_dietitian",
        "title": "Nutrition & Dietitian Assessment",
        "primary_reviewer": "dietitian",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "P": {
        "code": "P",
        "key": "specialist_consultations",
        "title": "Specialist Consultations",
        "primary_reviewer": "consulting_specialist",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "Q": {
        "code": "Q",
        "key": "physiotherapy_rehabilitation",
        "title": "Physiotherapy & Rehabilitation",
        "primary_reviewer": "physiotherapist",
        "additional_reviewer": "rehabilitation_specialist",
        "critical": False,
    },
    "R": {
        "code": "R",
        "key": "clinical_course_management",
        "title": "Clinical Course & Management",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "intensivist",
        "critical": False,
    },
    "S": {
        "code": "S",
        "key": "daily_clinical_assessment",
        "title": "Daily Clinical Assessment",
        "primary_reviewer": "duty_doctor",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "T": {
        "code": "T",
        "key": "compliance_adherence",
        "title": "Compliance & Adherence",
        "primary_reviewer": "pharmacist",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
    "U": {
        "code": "U",
        "key": "treatment_plan_advice",
        "title": "Treatment Plan & Advice",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "duty_doctor",
        "critical": False,
    },
    "V": {
        "code": "V",
        "key": "discharge_information",
        "title": "Discharge Information",
        "primary_reviewer": "cardiologist",
        "additional_reviewer": "discharge_coordinator",
        "critical": True,
    },
    "W": {
        "code": "W",
        "key": "unclassified_unresolved",
        "title": "Unclassified & Unresolved Information",
        "primary_reviewer": "duty_doctor",
        "additional_reviewer": "cardiologist",
        "critical": False,
    },
}

# Configurable Critical Fact Registry for Omission Detection (Verification Section 18)
CRITICAL_FACT_REGISTRY: List[Dict[str, Any]] = [
    {"key": "lvef", "label": "Left Ventricular Ejection Fraction (LVEF)", "category": "I", "patterns": [r"\blvef\b", r"\bef\b\s*[:=]?\s*\d+\s*%", r"ejection fraction"]},
    {"key": "troponin", "label": "Troponin", "category": "H", "patterns": [r"\btroponin\b", r"\bhs-?ctni\b", r"\btrop[\s-]?[it]\b"]},
    {"key": "creatinine", "label": "Serum Creatinine / Renal Function", "category": "H", "patterns": [r"\bcreatinine\b", r"\bs\.?\s*cr\b", r"\begfr\b"]},
    {"key": "potassium", "label": "Serum Potassium", "category": "H", "patterns": [r"\bpotassium\b", r"\bk\+\b", r"\bserum\s+k\b"]},
    {"key": "hba1c", "label": "HbA1c", "category": "H", "patterns": [r"\bhba1c\b", r"\bglycated\s+hemoglobin\b"]},
    {"key": "ldl", "label": "LDL Cholesterol", "category": "H", "patterns": [r"\bldl\b"]},
    {"key": "major_diagnosis", "label": "Major Cardiac Diagnosis", "category": "K", "patterns": [r"\bstemi\b", r"\bnstemi\b", r"\bacs\b", r"\bmyocardial infarction\b", r"\bcoronary artery disease\b", r"\bheart failure\b", r"\batrial fibrillation\b"]},
    {"key": "pci_cabg_stent", "label": "PCI / CABG / Stent Procedure", "category": "M", "patterns": [r"\bpci\b", r"\bcabg\b", r"\bangioplasty\b", r"\bstent\b", r"\bangiogram\b"]},
    {"key": "antiplatelet_anticoagulant", "label": "Antiplatelet / Anticoagulant Therapy", "category": "L", "patterns": [r"\baspirin\b", r"\becosprin\b", r"\bclopidogrel\b", r"\bticagrelor\b", r"\bprasugrel\b", r"\bapixaban\b", r"\brivaroxaban\b", r"\bwarfarin\b", r"\bheparin\b"]},
    {"key": "beta_blocker", "label": "Beta Blocker", "category": "L", "patterns": [r"\bmetoprolol\b", r"\bcarvedilol\b", r"\bbisoprolol\b", r"\batenolol\b", r"\bnebivolol\b"]},
    {"key": "allergy", "label": "Documented Allergy", "category": "F", "patterns": [r"\ballerg(?:y|ic|ies)\b", r"\badverse\s+reaction\b"]},
]
