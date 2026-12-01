"""
Clinical Workspace Constants — 31 Patient 360° Categories, Controlled OPD/IPD
Status Transitions, 11 Manual Note Templates, and Data Provenance Categories.
"""

from enum import Enum
from typing import Any, Dict, List, Set


class DataSourceProvenance(str, Enum):
    SYNTHETIC = "SYNTHETIC"
    PUBLIC_DATASET = "PUBLIC_DATASET"
    RESTRICTED_RESEARCH_DATASET = "RESTRICTED_RESEARCH_DATASET"
    AUTHORIZED_CLINICAL_RECORD = "AUTHORIZED_CLINICAL_RECORD"
    MANUAL_ENTRY = "MANUAL_ENTRY"


class OPDStatus(str, Enum):
    REGISTERED = "REGISTERED"
    WAITING = "WAITING"
    IN_CONSULTATION = "IN_CONSULTATION"
    INVESTIGATIONS_PENDING = "INVESTIGATIONS_PENDING"
    REVIEW_PENDING = "REVIEW_PENDING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


OPD_TRANSITIONS: Dict[str, Set[str]] = {
    "REGISTERED": {"WAITING", "IN_CONSULTATION", "CANCELLED"},
    "WAITING": {"IN_CONSULTATION", "CANCELLED"},
    "IN_CONSULTATION": {"INVESTIGATIONS_PENDING", "REVIEW_PENDING", "COMPLETED", "CANCELLED"},
    "INVESTIGATIONS_PENDING": {"IN_CONSULTATION", "REVIEW_PENDING", "COMPLETED", "CANCELLED"},
    "REVIEW_PENDING": {"COMPLETED", "IN_CONSULTATION"},
    "COMPLETED": {"REVIEW_PENDING"},
    "CANCELLED": set(),
}


class IPDStatus(str, Enum):
    ADMISSION_PENDING = "ADMISSION_PENDING"
    ADMITTED = "ADMITTED"
    UNDER_OBSERVATION = "UNDER_OBSERVATION"
    TRANSFERRED = "TRANSFERRED"
    DISCHARGE_PLANNED = "DISCHARGE_PLANNED"
    DISCHARGED = "DISCHARGED"
    CANCELLED = "CANCELLED"


IPD_TRANSITIONS: Dict[str, Set[str]] = {
    "ADMISSION_PENDING": {"ADMITTED", "CANCELLED"},
    "ADMITTED": {"UNDER_OBSERVATION", "TRANSFERRED", "DISCHARGE_PLANNED", "DISCHARGED", "CANCELLED"},
    "UNDER_OBSERVATION": {"ADMITTED", "TRANSFERRED", "DISCHARGE_PLANNED", "DISCHARGED"},
    "TRANSFERRED": {"ADMITTED", "UNDER_OBSERVATION", "DISCHARGE_PLANNED", "DISCHARGED"},
    "DISCHARGE_PLANNED": {"DISCHARGED", "ADMITTED"},
    "DISCHARGED": set(),
    "CANCELLED": set(),
}


CLINICAL_NOTE_TEMPLATES: List[Dict[str, Any]] = [
    {"code": "opd_consultation", "label": "OPD Consultation Note", "default_category": "C", "sections": ["Chief Complaint", "History", "Vitals & Exam", "Assessment", "Plan & Follow-up"]},
    {"code": "admission_note", "label": "Inpatient Admission Note", "default_category": "B", "sections": ["Reason for Admission", "Presenting History", "Initial Vitals", "Working Assessment", "Initial Orders"]},
    {"code": "daily_progress_note", "label": "Daily Progress Note (SOAP)", "default_category": "S", "sections": ["Subjective", "Objective", "Assessment", "Plan"]},
    {"code": "nursing_observation", "label": "Nursing Observation & Chart", "default_category": "N", "sections": ["Patient Comfort & Pain", "Vitals & Intake/Output", "Medications Administered", "Escalations"]},
    {"code": "specialist_consultation", "label": "Specialist Consultation Note", "default_category": "P", "sections": ["Consulting Specialty", "Reason", "Specialist Findings", "Recommendations"]},
    {"code": "investigation_note", "label": "Investigation Review Note", "default_category": "I", "sections": ["Investigation Type", "Documented Findings", "Clinical Correlation"]},
    {"code": "procedure_note", "label": "Procedure / Cath Note", "default_category": "M", "sections": ["Procedure", "Indication", "Access & Technique", "Findings", "Complications & Outcome"]},
    {"code": "medication_reconciliation", "label": "Medication Reconciliation Note", "default_category": "L", "sections": ["Home Medications", "Continued", "Modified / New", "Discontinued & Reason"]},
    {"code": "dietitian_assessment", "label": "Dietitian & Nutrition Assessment", "default_category": "O", "sections": ["Nutritional Status", "Prescribed Diet", "Fluid & Sodium Target", "Compliance"]},
    {"code": "discharge_note", "label": "Discharge Planning Note", "default_category": "V", "sections": ["Condition at Discharge", "Discharge Advice", "Warning Signs", "Pending Tests"]},
    {"code": "followup_note", "label": "Post-Discharge Follow-up Note", "default_category": "V", "sections": ["Interval History", "Adherence", "Current Status", "Next Review"]},
]


# 31 Patient 360° Navigation Categories grouped cleanly (Section 14)
PATIENT_360_CATEGORIES: List[Dict[str, Any]] = [
    {"id": "overview", "order": 1, "group": "Summary & Identity", "label": "Overview", "master_codes": []},
    {"id": "demographics", "order": 2, "group": "Summary & Identity", "label": "Demographics", "master_codes": ["A"]},
    {"id": "encounter_history", "order": 3, "group": "Summary & Identity", "label": "Encounter History", "master_codes": []},
    {"id": "emergency_presentation", "order": 4, "group": "Presentation & History", "label": "Emergency Presentation", "master_codes": ["B"]},
    {"id": "presenting_history", "order": 5, "group": "Presentation & History", "label": "Presenting History", "master_codes": ["C"]},
    {"id": "past_medical_history", "order": 6, "group": "Presentation & History", "label": "Past Medical History", "master_codes": ["D"], "fact_filter": "medical"},
    {"id": "surgical_history", "order": 7, "group": "Presentation & History", "label": "Surgical History", "master_codes": ["D"], "fact_filter": "surgical"},
    {"id": "risk_factors", "order": 8, "group": "Presentation & History", "label": "Risk Factors", "master_codes": ["E"]},
    {"id": "allergies", "order": 9, "group": "Presentation & History", "label": "Allergies", "master_codes": ["F"]},
    {"id": "vitals", "order": 10, "group": "Observations & Labs", "label": "Vitals", "master_codes": ["G"]},
    {"id": "laboratory_investigations", "order": 11, "group": "Observations & Labs", "label": "Laboratory Investigations", "master_codes": ["H"]},
    {"id": "ecg", "order": 12, "group": "Cardiac & Imaging", "label": "ECG", "master_codes": ["I"], "fact_filter": "ecg"},
    {"id": "echocardiography", "order": 13, "group": "Cardiac & Imaging", "label": "Echocardiography", "master_codes": ["I"], "fact_filter": "echo"},
    {"id": "other_cardiac_investigations", "order": 14, "group": "Cardiac & Imaging", "label": "Other Cardiac Investigations", "master_codes": ["I"], "fact_filter": "other_cardiac"},
    {"id": "radiology", "order": 15, "group": "Cardiac & Imaging", "label": "Radiology", "master_codes": ["J"]},
    {"id": "diagnosis_assessment", "order": 16, "group": "Assessment & Therapy", "label": "Diagnosis & Assessment", "master_codes": ["K"]},
    {"id": "medications", "order": 17, "group": "Assessment & Therapy", "label": "Medications", "master_codes": ["L"]},
    {"id": "procedures", "order": 18, "group": "Assessment & Therapy", "label": "Procedures", "master_codes": ["M"]},
    {"id": "clinical_course", "order": 19, "group": "Assessment & Therapy", "label": "Clinical Course & Management", "master_codes": ["R"]},
    {"id": "nursing_assessment", "order": 20, "group": "Multidisciplinary Care", "label": "Nursing Assessment", "master_codes": ["N"]},
    {"id": "nutrition_dietitian", "order": 21, "group": "Multidisciplinary Care", "label": "Nutrition & Dietitian", "master_codes": ["O"]},
    {"id": "specialist_consultations", "order": 22, "group": "Multidisciplinary Care", "label": "Specialist Consultations", "master_codes": ["P"]},
    {"id": "physiotherapy_rehab", "order": 23, "group": "Multidisciplinary Care", "label": "Physiotherapy & Rehab", "master_codes": ["Q"]},
    {"id": "daily_clinical_assessment", "order": 24, "group": "Multidisciplinary Care", "label": "Daily Clinical Assessment", "master_codes": ["S"]},
    {"id": "treatment_advice", "order": 25, "group": "Plans & Discharge", "label": "Treatment & Advice", "master_codes": ["U"]},
    {"id": "compliance_adherence", "order": 26, "group": "Plans & Discharge", "label": "Compliance & Adherence", "master_codes": ["T"]},
    {"id": "discharge_followup", "order": 27, "group": "Plans & Discharge", "label": "Discharge & Follow-up", "master_codes": ["V"]},
    {"id": "clinical_documents", "order": 28, "group": "Records & Verification", "label": "Clinical Documents", "master_codes": []},
    {"id": "longitudinal_timeline", "order": 29, "group": "Records & Verification", "label": "Longitudinal Timeline", "master_codes": []},
    {"id": "ai_verification", "order": 30, "group": "Records & Verification", "label": "AI Verification", "master_codes": []},
    {"id": "physician_review", "order": 31, "group": "Records & Verification", "label": "Physician Review", "master_codes": ["W"]},
]
