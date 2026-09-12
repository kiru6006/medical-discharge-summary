"""
Cardiology Discharge Summary Agent — Data Category Mapping Configuration
Defines explicit mapping from (document_type, data_type) -> target patient summary card/category.
"""

from typing import Dict, Any, List, Optional, Tuple

# Priority definitions matching UI Spec
PRIORITY_CRITICAL = "critical"  # 🔴
PRIORITY_HIGH = "high"          # 🟠
PRIORITY_MEDIUM = "medium"      # 🟡
PRIORITY_STANDARD = "standard"  # 🟢

# Target Summary Card Definitions
SUMMARY_CARDS = {
    "primary_diagnosis": {
        "title": "Primary Diagnosis",
        "priority": PRIORITY_CRITICAL,
        "format": "text",
        "description": "Primary admission and discharge diagnosis"
    },
    "critical_labs": {
        "title": "Critical Lab Values",
        "priority": PRIORITY_CRITICAL,
        "format": "table",
        "description": "Lab values >2x URL or clinically critical"
    },
    "medications": {
        "title": "Medications",
        "priority": PRIORITY_CRITICAL,
        "format": "table",
        "description": "Discharge and reconciliation medications"
    },
    "secondary_diagnoses": {
        "title": "Secondary Diagnoses",
        "priority": PRIORITY_HIGH,
        "format": "text",
        "description": "Associated secondary conditions"
    },
    "comorbidities": {
        "title": "Comorbidities & Past History",
        "priority": PRIORITY_HIGH,
        "format": "text",
        "description": "Longitudinal comorbidities and risk factors"
    },
    "key_imaging": {
        "title": "Key Imaging & Diagnostics",
        "priority": PRIORITY_HIGH,
        "format": "structured_form",
        "description": "2D Echo, Cath/Angio, ECG, CT/MRI findings"
    },
    "procedures": {
        "title": "Procedures & Interventions",
        "priority": PRIORITY_HIGH,
        "format": "text",
        "description": "PCI, CABG, valve repairs, pacemakers, surgeries"
    },
    "lab_summary": {
        "title": "Lab Summary",
        "priority": PRIORITY_MEDIUM,
        "format": "table",
        "description": "Standard categorized blood and biochemical tests"
    },
    "hospital_course": {
        "title": "Hospital Course",
        "priority": PRIORITY_MEDIUM,
        "format": "text",
        "description": "Inpatient narrative trajectory and ICU course"
    },
    "follow_up_plan": {
        "title": "Follow-up & Instructions",
        "priority": PRIORITY_STANDARD,
        "format": "text",
        "description": "OPD visit schedule, lifestyle advice, red flag warnings"
    },
    "condition": {
        "title": "Condition at Discharge",
        "priority": PRIORITY_STANDARD,
        "format": "text",
        "description": "Discharge vitals and physical status"
    }
}

# (document_type, extracted_data_type) -> target_category
DOCUMENT_DATA_TYPE_CATEGORY_MAP: Dict[Tuple[str, str], str] = {
    # Lab Report
    ("lab_report", "lab_result"): "lab_summary",
    ("lab_report", "vital_sign"): "condition",
    
    # 2D Echo Report
    ("echo_report", "echo_finding"): "key_imaging",
    ("echo_report", "vital_sign"): "condition",
    
    # Cath / Coronary Angiogram
    ("cath_report", "cath_finding"): "key_imaging",
    ("cath_report", "procedure"): "procedures",
    
    # Discharge Summary
    ("discharge_summary", "diagnosis"): "primary_diagnosis",
    ("discharge_summary", "procedure"): "procedures",
    ("discharge_summary", "medication"): "medications",
    ("discharge_summary", "lab_result"): "lab_summary",
    ("discharge_summary", "vital_sign"): "condition",
    ("discharge_summary", "hospital_course_event"): "hospital_course",
    ("discharge_summary", "follow_up"): "follow_up_plan",
    ("discharge_summary", "echo_finding"): "key_imaging",
    ("discharge_summary", "cath_finding"): "key_imaging",
    ("discharge_summary", "imaging_finding"): "key_imaging",
    ("discharge_summary", "ecg_finding"): "key_imaging",
    
    # Prescription
    ("prescription", "medication"): "medications",
    
    # Progress Note
    ("progress_note", "vital_sign"): "condition",
    ("progress_note", "medication"): "medications",
    ("progress_note", "hospital_course_event"): "hospital_course",
    ("progress_note", "lab_result"): "lab_summary",
    
    # Operative Note
    ("operative_note", "procedure"): "procedures",
    ("operative_note", "diagnosis"): "primary_diagnosis",
    ("operative_note", "medication"): "medications",
    
    # Referral Letter / Consultation
    ("referral_letter", "diagnosis"): "comorbidities",
    ("referral_letter", "medication"): "medications",
    ("referral_letter", "follow_up"): "follow_up_plan",
    
    # Imaging Report
    ("imaging_report", "imaging_finding"): "key_imaging",
    
    # ECG Report
    ("ecg_report", "ecg_finding"): "key_imaging",
    
    # Generic Clinical Fallback
    ("clinical_note", "diagnosis"): "primary_diagnosis",
    ("clinical_note", "medication"): "medications",
    ("clinical_note", "procedure"): "procedures",
    ("clinical_note", "lab_result"): "lab_summary",
    ("clinical_note", "vital_sign"): "condition",
    ("clinical_note", "echo_finding"): "key_imaging",
    ("clinical_note", "cath_finding"): "key_imaging",
    ("clinical_note", "hospital_course_event"): "hospital_course",
    ("clinical_note", "follow_up"): "follow_up_plan",
}

# Fallback mapping purely based on data_type if document_type is unknown
DEFAULT_DATA_TYPE_CATEGORY_MAP: Dict[str, str] = {
    "diagnosis": "primary_diagnosis",
    "procedure": "procedures",
    "medication": "medications",
    "lab_result": "lab_summary",
    "vital_sign": "condition",
    "echo_finding": "key_imaging",
    "cath_finding": "key_imaging",
    "imaging_finding": "key_imaging",
    "ecg_finding": "key_imaging",
    "hospital_course_event": "hospital_course",
    "follow_up": "follow_up_plan",
}

def resolve_target_category(document_type: Optional[str], data_type: str, data: Optional[Dict[str, Any]] = None) -> str:
    """
    Resolve which summary card an extracted clinical item belongs to.
    If the item is an abnormal critical lab value, it also triggers 'critical_labs'.
    """
    normalized_doc_type = (document_type or "clinical_note").lower().strip()
    normalized_data_type = data_type.lower().strip()
    
    # Special check: critical abnormal lab result
    if normalized_data_type == "lab_result" and data:
        is_abnormal = data.get("is_abnormal", False)
        direction = str(data.get("abnormality_direction", "")).lower()
        significance = str(data.get("clinical_significance", "")).lower()
        if is_abnormal and ("critical" in direction or "critical" in significance or direction in ("critical_high", "critical_low")):
            return "critical_labs"
            
    # Lookup in explicit map
    key = (normalized_doc_type, normalized_data_type)
    if key in DOCUMENT_DATA_TYPE_CATEGORY_MAP:
        return DOCUMENT_DATA_TYPE_CATEGORY_MAP[key]
        
    # Fallback to general data_type map
    return DEFAULT_DATA_TYPE_CATEGORY_MAP.get(normalized_data_type, "hospital_course")

def get_category_metadata(category_key: str) -> Dict[str, Any]:
    """Retrieve metadata (title, priority, format) for a category key."""
    return SUMMARY_CARDS.get(category_key, {
        "title": category_key.replace("_", " ").title(),
        "priority": PRIORITY_STANDARD,
        "format": "text",
        "description": "General clinical information"
    })
