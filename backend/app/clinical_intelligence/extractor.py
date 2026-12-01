"""
Stages 3, 7, 8, 9 & Duplicate/Conflict Engine for Clinical Document Intelligence.
- Page-level document classification (handles multi-page mixed PDFs)
- Clinical entity extraction capturing negation, uncertainty, planned vs completed
  procedures, ordered vs administered medications, nutrition, nursing, rehab, labs,
  echo/cath/ECG, imaging, and preserving unclassified facts in Category W.
- Lab normalization using existing backend/app/config/lab_reference.py
- Duplicate mention vs same-date contradiction vs longitudinal distinct-date detection.
"""

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

from app.config.lab_reference import standardize_test_name, normalize_unit, TEST_NAME_MAP
from app.clinical_intelligence.constants import (
    MASTER_CATEGORIES,
    ClinicalEventStatus,
    ExtractionStatus,
    NegationStatus,
    UncertaintyStatus,
)


@dataclass
class ExtractedFactDraft:
    master_category: str
    fact_type: str
    fact_label: str
    original_text: str
    page_number: int = 1
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    table_row: Optional[int] = None
    table_col: Optional[int] = None
    evidence_type: str = "native_text"
    original_value: Optional[str] = None
    original_unit: Optional[str] = None
    normalized_value: Optional[str] = None
    normalized_unit: Optional[str] = None
    normalized_term: Optional[str] = None
    conversion_method: Optional[str] = None
    structured_payload: Dict[str, Any] = field(default_factory=dict)
    extraction_status: str = ExtractionStatus.EXTRACTED.value
    clinical_event_status: str = ClinicalEventStatus.CURRENT.value
    negation_status: str = NegationStatus.AFFIRMED.value
    uncertainty_status: str = UncertaintyStatus.CERTAIN.value
    clinical_event_date: Optional[datetime] = None
    confidence: float = 0.88


# ---------------------------------------------------------------------------
# Stage 3: Page-level Classification
# ---------------------------------------------------------------------------
PAGE_CATEGORY_RULES: List[Tuple[str, str, str, List[str]]] = [
    # (page_category, default_department, default_role, keywords)
    ("echo_report", "cardiology", "echocardiography_technician", ["echocardiogram", "2d echo", "lvef", "transthoracic", "rwma", "mitral valve", "ejection fraction"]),
    ("cath_report", "cardiology", "cardiologist", ["coronary angiogram", "coronary angiography", "cath lab", "timi", "lad", "lcx", "rca", "stent", "angioplasty"]),
    ("ecg_report", "cardiology", "cardiologist", ["electrocardiogram", "12-lead ecg", "ecg report", "sinus rhythm", "st elevation", "qtc", "bundle branch"]),
    ("lab_report", "laboratory", "laboratory_professional", ["laboratory report", "biochemistry", "hematology", "reference range", "troponin", "hemoglobin", "creatinine", "lipid profile", "hba1c"]),
    ("nursing_chart", "nursing", "registered_nurse", ["nursing chart", "nursing note", "nursing assessment", "intake/output", "intake output", "fluid intake", "pain score", "medication administration record", "mar:"]),
    ("dietitian_note", "nutrition", "dietitian", ["dietitian", "nutrition assessment", "diet plan", "fluid restriction", "low sodium diet", "calorie target", "dietary advice"]),
    ("physiotherapy_note", "physiotherapy", "physiotherapist", ["physiotherapy", "rehabilitation", "mobility assessment", "ambulation", "cardiac rehab", "exercise tolerance"]),
    ("radiology_report", "radiology", "radiologist", ["chest x-ray", "cxr", "ct thorax", "mri", "radiology report", "ultrasound abdomen", "cardiomegaly"]),
    ("prescription", "pharmacy", "pharmacist", ["rx:", "prescription", "medication order", "tab.", "cap.", "inj.", "sig:"]),
    ("discharge_summary", "cardiology", "cardiologist", ["discharge summary", "discharge diagnosis", "condition at discharge", "discharge medications", "follow-up plan"]),
    ("admission_note", "emergency_medicine", "emergency_physician", ["admission note", "emergency presentation", "chief complaint", "history of presenting illness", "presented with", "er note"]),
    ("progress_note", "cardiology", "duty_doctor", ["progress note", "daily round", "ward round", "soap note", "day 1", "day 2", "day 3"]),
    ("consultation_note", "internal_medicine", "consulting_specialist", ["consultation note", "specialist consult", "nephrology consult", "endocrinology consult", "pulmonology consult"]),
]


def classify_page(text: str, tables: Optional[List[Dict[str, Any]]] = None) -> Tuple[str, Optional[str], Optional[str], Optional[date]]:
    """Classify a single page independently (supports multi-page mixed PDFs — Scenario 11)."""
    lowered = (text or "").lower()
    best_cat = "unclassified"
    best_dept: Optional[str] = None
    best_role: Optional[str] = None
    best_hits = 0

    for cat, dept, role, keywords in PAGE_CATEGORY_RULES:
        hits = sum(1 for kw in keywords if kw in lowered)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
            best_dept = dept
            best_role = role

    if best_cat == "unclassified" and tables:
        best_cat = "lab_report"
        best_dept = "laboratory"
        best_role = "laboratory_professional"

    parsed_date = extract_first_date(text)
    return best_cat, best_dept, best_role, parsed_date


def extract_first_date(text: str) -> Optional[date]:
    if not text:
        return None
    # YYYY-MM-DD
    m = re.search(r"\b(20\d{2}|19\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    # DD/MM/YYYY or DD-MM-YYYY
    m2 = re.search(r"\b(0?[1-9]|[12]\d|3[01])[-/](0?[1-9]|1[0-2])[-/](20\d{2}|19\d{2})\b", text)
    if m2:
        try:
            return date(int(m2.group(3)), int(m2.group(2)), int(m2.group(1)))
        except ValueError:
            pass
    # 12 Jan 2026 / Jan 12, 2026
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    m3 = re.search(r"\b(0?[1-9]|[12]\d|3[01])\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+(20\d{2}|19\d{2})\b", text, re.IGNORECASE)
    if m3:
        try:
            return date(int(m3.group(3)), months[m3.group(2).lower()[:3]], int(m3.group(1)))
        except ValueError:
            pass
    return None


def _normalize_lab(test_name: str, val_str: str, unit: Optional[str]) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Normalize lab name and value/unit via existing lab_reference.py without inventing terms."""
    cleaned = re.sub(r"\s+", " ", test_name.strip())
    std_name = standardize_test_name(cleaned)
    norm_term = std_name if std_name != cleaned or cleaned in TEST_NAME_MAP.values() else None

    norm_unit = normalize_unit(unit) if unit else None
    conv_method = "lab_reference_map" if (norm_term or (unit and norm_unit != unit)) else None
    return val_str, norm_unit, norm_term, conv_method


def _detect_negation(sentence: str, term_pos: int = 0) -> str:
    prefix = sentence[max(0, term_pos - 35):term_pos].lower()
    if re.search(r"\b(no|denies|denied|without|negative\s+for|absent|ruled\s+out|not\s+present)\b", prefix):
        return NegationStatus.NEGATED.value
    return NegationStatus.AFFIRMED.value


def _detect_uncertainty(sentence: str) -> str:
    low = sentence.lower()
    if re.search(r"\b(unclear|illegible|\?\?\?|ambiguous|indeterminate|cannot\s+read)\b", low):
        return UncertaintyStatus.AMBIGUOUS.value
    if re.search(r"\b(suspected|possible|probable|likely|rule\s+out|\?\s*[a-z]+|query|may\s+be|suggestive\s+of)\b", low):
        return UncertaintyStatus.UNCERTAIN.value
    return UncertaintyStatus.CERTAIN.value


def extract_facts_from_page(
    text: str,
    page_number: int,
    page_category: str,
    tables: Optional[List[Dict[str, Any]]] = None,
    charts: Optional[List[Dict[str, Any]]] = None,
    default_event_date: Optional[date] = None,
    is_ocr: bool = False,
    has_handwriting: bool = False,
) -> List[ExtractedFactDraft]:
    """
    Extract structured clinical facts from a single page with strict evidence offsets,
    preserving negation, uncertainty, clinical status, and routing uncategorized items to Category W.
    """
    facts: List[ExtractedFactDraft] = []
    evidence_type = "handwritten" if has_handwriting else ("ocr_text" if is_ocr else "native_text")
    page_dt = datetime.combine(default_event_date, datetime.min.time()) if default_event_date else None

    # ------------------------------------------------------------------
    # 1. Structured Tables -> Preserve row/col & test-value-unit linkage
    # ------------------------------------------------------------------
    if tables:
        for tbl in tables:
            headers = [h.lower() for h in tbl.get("headers", [])]
            for r_idx, row in enumerate(tbl.get("rows", []), start=1):
                if not row or not any(c.strip() for c in row):
                    continue
                test_col = 0
                val_col = 1 if len(row) > 1 else 0
                unit_col = 2 if len(row) > 2 else None
                ref_col = 3 if len(row) > 3 else None

                # Align columns by header names when present
                for i, h in enumerate(headers):
                    if any(k in h for k in ["test", "parameter", "investigation", "analyte"]):
                        test_col = i
                    elif any(k in h for k in ["result", "value", "observed"]):
                        val_col = i
                    elif "unit" in h:
                        unit_col = i
                    elif any(k in h for k in ["ref", "normal", "range", "interval"]):
                        ref_col = i

                test_name = row[test_col].strip() if test_col < len(row) else ""
                val_str = row[val_col].strip() if val_col < len(row) else ""
                unit_str = row[unit_col].strip() if (unit_col is not None and unit_col < len(row)) else None
                ref_str = row[ref_col].strip() if (ref_col is not None and ref_col < len(row)) else None

                if not test_name or not val_str or test_name.lower() in {"test", "parameter", "investigation"}:
                    continue
                norm_val, norm_unit, std_name, conv = _normalize_lab(test_name, val_str, unit_str)
                facts.append(ExtractedFactDraft(
                    master_category="H",
                    fact_type="lab_result",
                    fact_label=std_name or test_name,
                    original_text=" | ".join(row),
                    page_number=page_number,
                    table_row=r_idx,
                    table_col=val_col,
                    evidence_type="table_cell",
                    original_value=val_str,
                    original_unit=unit_str,
                    normalized_value=norm_val,
                    normalized_unit=norm_unit,
                    normalized_term=std_name,
                    conversion_method=conv,
                    structured_payload={"test_name": test_name, "reference_range": ref_str},
                    clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                    clinical_event_date=page_dt,
                    confidence=0.94,
                ))

    # ------------------------------------------------------------------
    # 2. Charts / Graphs (Scenario 13: never invent unreadable values)
    # ------------------------------------------------------------------
    if charts:
        for ch in charts:
            readable = ch.get("readable", False)
            facts.append(ExtractedFactDraft(
                master_category="G" if "vital" in str(ch.get("chart_type", "")).lower() else "W",
                fact_type="chart_observation",
                fact_label=f"Chart: {ch.get('chart_type', 'clinical_graph')}",
                original_text=ch.get("uncertainty_note", "Clinical chart detected"),
                page_number=page_number,
                evidence_type="chart_plot",
                original_value=ch.get("direction_of_change") if readable else None,
                structured_payload=ch,
                extraction_status=ExtractionStatus.EXTRACTED.value if readable else ExtractionStatus.UNCERTAIN.value,
                uncertainty_status=UncertaintyStatus.ESTIMATED_FROM_CHART.value if readable else UncertaintyStatus.AMBIGUOUS.value,
                clinical_event_status=ClinicalEventStatus.UNKNOWN.value if not readable else ClinicalEventStatus.CURRENT.value,
                clinical_event_date=page_dt,
                confidence=0.45 if not readable else 0.72,
            ))

    if not text:
        return facts

    # ------------------------------------------------------------------
    # 3. Line / Sentence-level extraction preserving offsets & clinical semantics
    # ------------------------------------------------------------------
    cursor = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        start_idx = text.find(raw_line, cursor)
        end_idx = start_idx + len(raw_line) if start_idx >= 0 else None
        cursor = (end_idx or cursor)

        if not line or line.startswith("[UNTRUSTED_DIRECTIVE_NEUTRALIZED"):
            continue

        line_date = extract_first_date(line)
        ev_dt = datetime.combine(line_date, datetime.min.time()) if line_date else page_dt
        matched_line = False
        low = line.lower()

        # --- A. Emergency / Presenting Symptoms (Scenario 1) ---
        symptom_patterns = [
            (r"\b(chest\s+pain|angina|retrosternal\s+pain)\b", "Chest pain"),
            (r"\b(breathlessness|dyspnea|dyspnoea|shortness\s+of\s+breath|orthopnea)\b", "Breathlessness"),
            (r"\b(palpitations?)\b", "Palpitations"),
            (r"\b(syncope|presyncope|dizziness)\b", "Syncope"),
            (r"\b(diaphoresis|sweating)\b", "Diaphoresis"),
            (r"\b(pedal\s+edema|leg\s+swelling)\b", "Peripheral edema"),
        ]
        for pat, label in symptom_patterns:
            m = re.search(pat, line, re.IGNORECASE)
            if m:
                neg = _detect_negation(line, m.start())
                unc = _detect_uncertainty(line)
                cat = "B" if page_category in {"admission_note", "unclassified"} or "since" in low or "emergency" in low else "C"
                facts.append(ExtractedFactDraft(
                    master_category=cat,
                    fact_type="symptom",
                    fact_label=label,
                    original_text=line,
                    page_number=page_number,
                    char_start=start_idx,
                    char_end=end_idx,
                    evidence_type=evidence_type,
                    original_value=m.group(1),
                    normalized_term=label,
                    negation_status=neg,
                    uncertainty_status=unc,
                    clinical_event_status=ClinicalEventStatus.CURRENT.value,
                    clinical_event_date=ev_dt,
                    confidence=0.90 if not has_handwriting else 0.80,
                ))
                matched_line = True

        # --- B. Cardiology Investigations: LVEF, ECG, Angiography (Category I) ---
        lvef_m = re.search(r"\b(?:LVEF|EF|Ejection\s+Fraction)\s*(?:is|was|=|:|approx\.?|approximately)?\s*(\d{1,2}(?:\.\d)?)\s*%", line, re.IGNORECASE)
        if lvef_m:
            val = lvef_m.group(1)
            facts.append(ExtractedFactDraft(
                master_category="I",
                fact_type="cardiac_investigation",
                fact_label="LVEF",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=val,
                original_unit="%",
                normalized_value=val,
                normalized_unit="%",
                normalized_term="LVEF",
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                clinical_event_date=ev_dt,
                confidence=0.95 if not is_ocr else 0.82,
            ))
            matched_line = True

        if re.search(r"\b(ecg|ekg|sinus\s+rhythm|st[\s-]?elevation|t[\s-]?wave\s+inversion|atrial\s+fibrillation|lbbb|rbbb)\b", low):
            facts.append(ExtractedFactDraft(
                master_category="I",
                fact_type="cardiac_investigation",
                fact_label="ECG Interpretation",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                uncertainty_status=_detect_uncertainty(line),
                clinical_event_date=ev_dt,
                confidence=0.90,
            ))
            matched_line = True

        # --- C. Procedures & Interventions — Planned vs Completed (Scenario 3, Category M) ---
        proc_m = re.search(
            r"\b(coronary\s+angiogram|coronary\s+angiography|angioplasty|primary\s+pci|pci|stent(?:\s+placement|\s+insertion)?|cabg|bypass\s+surgery|pacemaker)\b",
            line,
            re.IGNORECASE,
        )
        if proc_m:
            proc_name = proc_m.group(1)
            if re.search(r"\b(plan(?:ned)?\s+for|planned|advised|for\s+possible|scheduled\s+for|consider|conditional|sos|if\s+indicated)\b", low):
                ev_status = ClinicalEventStatus.PLANNED.value
            elif re.search(r"\b(ordered|requested)\b", low):
                ev_status = ClinicalEventStatus.ORDERED.value
            elif re.search(r"\b(cancelled|canceled|deferred|aborted)\b", low):
                ev_status = ClinicalEventStatus.CANCELLED.value
            elif re.search(r"\b(previous|prior|history\s+of|h/o|in\s+20\d{2})\b", low):
                ev_status = ClinicalEventStatus.HISTORICAL.value
            elif re.search(r"\b(underwent|performed|completed|done|deployed|placed|inserted|successful)\b", low):
                ev_status = ClinicalEventStatus.COMPLETED.value
            else:
                ev_status = ClinicalEventStatus.UNKNOWN.value

            cat = "D" if ev_status == ClinicalEventStatus.HISTORICAL.value else "M"
            facts.append(ExtractedFactDraft(
                master_category=cat,
                fact_type="procedure",
                fact_label=proc_name.upper() if len(proc_name) <= 4 else proc_name.title(),
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=proc_name,
                normalized_term=proc_name.upper() if len(proc_name) <= 4 else proc_name.title(),
                clinical_event_status=ev_status,
                negation_status=_detect_negation(line, proc_m.start()),
                uncertainty_status=_detect_uncertainty(line),
                clinical_event_date=ev_dt,
                confidence=0.92,
            ))
            matched_line = True

        # --- D. Unclear / Ambiguous Medication Handwriting (Scenario 2) ---
        if re.search(r"(?:rx|tab|cap|inj|med(?:ication)?|drug)\b.*(?:\[unclear\]|\?\?\?|illegible|unclear|unreadable)", low) or (
            re.search(r"(?:\[unclear\]|\?\?\?|illegible)", low) and re.search(r"\b(mg|od|bd|tid|tab|cap|rx|dose|medication)\b", low)
        ):
            facts.append(ExtractedFactDraft(
                master_category="L",
                fact_type="medication",
                fact_label="Unclear Medication Entry",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type="handwritten",
                original_value=None,  # Never guess medication or dose!
                original_unit=None,
                extraction_status=ExtractionStatus.UNCERTAIN.value,
                uncertainty_status=UncertaintyStatus.AMBIGUOUS.value,
                clinical_event_status=ClinicalEventStatus.UNKNOWN.value,
                clinical_event_date=ev_dt,
                confidence=0.35,
                structured_payload={"requires_clinician_clarification": True, "guessed": False},
            ))
            matched_line = True

        # --- E. Medications — Ordered vs Administered (Scenario 7, Category L) ---
        med_m = re.search(
            r"\b(aspirin|ecosprin|clopidogrel|ticagrelor|prasugrel|atorvastatin|rosuvastatin|metoprolol|carvedilol|bisoprolol|ramipril|telmisartan|sacubitril|furosemide|spironolactone|apixaban|rivaroxaban|warfarin|heparin|enoxaparin|metformin|insulin|nitroglycerin|isosorbide|amlodipine|pantoprazole)\b(?:\s+(\d+(?:\.\d+)?)\s*(mg|mcg|g|iu|ml|units?))?(?:\s+(od|bd|bid|tid|tds|qid|hs|sos|stat|once\s+daily|twice\s+daily))?",
            line,
            re.IGNORECASE,
        )
        if med_m and not re.search(r"(?:\[unclear\]|\?\?\?|illegible)", low):
            drug = med_m.group(1)
            dose = med_m.group(2)
            unit = med_m.group(3)
            freq = med_m.group(4)
            if re.search(r"\b(administered|given\s+at|mar\b|nurse\s+administered|infused)\b", low):
                med_status = ClinicalEventStatus.ADMINISTERED.value
            elif re.search(r"\b(stopped|discontinued|held|withheld)\b", low):
                med_status = ClinicalEventStatus.CANCELLED.value
            elif page_category == "prescription" or re.search(r"\b(rx|prescribed|order(?:ed)?|start|tab\.|cap\.|advise)\b", low):
                med_status = ClinicalEventStatus.ORDERED.value
            else:
                med_status = ClinicalEventStatus.CURRENT.value

            facts.append(ExtractedFactDraft(
                master_category="L",
                fact_type="medication",
                fact_label=drug.title(),
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=f"{dose} {unit}".strip() if dose else drug.title(),
                original_unit=unit,
                normalized_term=drug.title(),
                structured_payload={"drug": drug.title(), "dose": dose, "unit": unit, "frequency": freq},
                clinical_event_status=med_status,
                negation_status=_detect_negation(line, med_m.start()),
                uncertainty_status=_detect_uncertainty(line),
                clinical_event_date=ev_dt,
                confidence=0.93,
            ))
            matched_line = True

        # --- F. Vitals (Category G) ---
        bp_m = re.search(r"\b(?:BP|Blood\s+Pressure)\s*[:=]?\s*(\d{2,3}\s*/\s*\d{2,3})\s*(mmhg)?", line, re.IGNORECASE)
        if bp_m:
            facts.append(ExtractedFactDraft(
                master_category="G",
                fact_type="vital",
                fact_label="Blood Pressure",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=bp_m.group(1).replace(" ", ""),
                original_unit="mmHg",
                normalized_value=bp_m.group(1).replace(" ", ""),
                normalized_unit="mmHg",
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                clinical_event_date=ev_dt,
                confidence=0.95,
            ))
            matched_line = True

        hr_m = re.search(r"\b(?:HR|Heart\s+Rate|Pulse)\s*[:=]?\s*(\d{2,3})\s*(bpm|/min)?", line, re.IGNORECASE)
        if hr_m:
            facts.append(ExtractedFactDraft(
                master_category="G",
                fact_type="vital",
                fact_label="Heart Rate",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=hr_m.group(1),
                original_unit="bpm",
                normalized_value=hr_m.group(1),
                normalized_unit="bpm",
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                clinical_event_date=ev_dt,
                confidence=0.94,
            ))
            matched_line = True

        spo2_m = re.search(r"\b(?:SpO2|Oxygen\s+Saturation)\s*[:=]?\s*(\d{2,3})\s*%", line, re.IGNORECASE)
        if spo2_m:
            facts.append(ExtractedFactDraft(
                master_category="G",
                fact_type="vital",
                fact_label="SpO2",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=spo2_m.group(1),
                original_unit="%",
                normalized_value=spo2_m.group(1),
                normalized_unit="%",
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                clinical_event_date=ev_dt,
                confidence=0.94,
            ))
            matched_line = True

        # --- G. Inline Lab Values (Category H) ---
        lab_inline_patterns = [
            (r"\b(Troponin[\s-]?[IT]?|hs-?cTnI)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(ng/mL|ng/L|pg/mL)?", "Troponin I"),
            (r"\b(?:Serum\s+)?(Creatinine|S\.?\s*Cr)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mg/dL|umol/L)?", "Serum Creatinine"),
            (r"\b(?:Serum\s+)?(Potassium|K\+)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mEq/L|mmol/L)?", "Potassium"),
            (r"\b(HbA1c)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(%)?", "HbA1c"),
            (r"\b(LDL(?:\s+Cholesterol)?)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mg/dL|mmol/L)?", "LDL Cholesterol"),
            (r"\b(Hemoglobin|Haemoglobin|Hb)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(g/dL|gm/dL)?", "Hemoglobin"),
        ]
        for pat, label in lab_inline_patterns:
            lm = re.search(pat, line, re.IGNORECASE)
            if lm:
                raw_val = lm.group(2)
                raw_unit = lm.group(3)
                n_val, n_unit, std_n, conv = _normalize_lab(label, raw_val, raw_unit)
                facts.append(ExtractedFactDraft(
                    master_category="H",
                    fact_type="lab_result",
                    fact_label=std_n or label,
                    original_text=line,
                    page_number=page_number,
                    char_start=start_idx,
                    char_end=end_idx,
                    evidence_type=evidence_type,
                    original_value=raw_val,
                    original_unit=raw_unit,
                    normalized_value=n_val,
                    normalized_unit=n_unit,
                    normalized_term=std_n or label,
                    conversion_method=conv,
                    clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                    clinical_event_date=ev_dt,
                    confidence=0.93,
                ))
                matched_line = True

        # --- H. Nutrition & Dietitian Assessment (Scenario 9, Category O) ---
        if page_category == "dietitian_note" or re.search(r"\b(diet\s+plan|fluid\s+restriction|low\s+sodium|low\s+salt|calorie|kcal|dietitian|nutrition(?:al)?\s+assessment|cardiac\s+diet)\b", low):
            fluid_m = re.search(r"fluid\s+restriction\s*(?:to|of|:)?\s*(\d+(?:\.\d+)?)\s*(ml/day|mL/day|L/day|l/day|ml|L)", line, re.IGNORECASE)
            cal_m = re.search(r"(\d{3,4})\s*(kcal(?:/day)?|calories(?:/day)?)", line, re.IGNORECASE)
            val = fluid_m.group(1) if fluid_m else (cal_m.group(1) if cal_m else None)
            unit = fluid_m.group(2) if fluid_m else (cal_m.group(2) if cal_m else None)
            facts.append(ExtractedFactDraft(
                master_category="O",
                fact_type="nutrition",
                fact_label="Fluid Restriction" if fluid_m else ("Calorie Target" if cal_m else "Nutrition / Diet Plan"),
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=val or line,
                original_unit=unit,
                normalized_value=val,
                normalized_unit=unit,
                clinical_event_status=ClinicalEventStatus.ORDERED.value,
                clinical_event_date=ev_dt,
                confidence=0.91,
            ))
            matched_line = True

        # --- I. Nursing Observations (Category N) ---
        if not matched_line and (page_category == "nursing_chart" or re.search(r"\b(nursing|intake\s*\d+|output\s*\d+|urine\s+output|pain\s+score|bedside\s+comfort|sleep\s+observation|escalated\s+to)\b", low)):
            facts.append(ExtractedFactDraft(
                master_category="N",
                fact_type="nursing_obs",
                fact_label="Nursing Observation",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.CURRENT.value,
                clinical_event_date=ev_dt,
                confidence=0.89,
            ))
            matched_line = True

        # --- J. Physiotherapy & Rehabilitation (Category Q) ---
        if not matched_line and (page_category == "physiotherapy_note" or re.search(r"\b(physiotherapy|ambulat|mobility|cardiac\s+rehab|rehabilitation\s+plan|walking\s+distance)\b", low)):
            facts.append(ExtractedFactDraft(
                master_category="Q",
                fact_type="rehab",
                fact_label="Physiotherapy / Mobility",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.CURRENT.value,
                clinical_event_date=ev_dt,
                confidence=0.88,
            ))
            matched_line = True

        # --- K. Allergies (Category F) ---
        if re.search(r"\b(allerg(?:y|ic|ies)|adverse\s+drug\s+reaction|nkda|no\s+known\s+drug\s+allergies)\b", low):
            neg = NegationStatus.NEGATED.value if ("nkda" in low or "no known" in low) else NegationStatus.AFFIRMED.value
            facts.append(ExtractedFactDraft(
                master_category="F",
                fact_type="allergy",
                fact_label="Allergy / Adverse Reaction",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                negation_status=neg,
                uncertainty_status=_detect_uncertainty(line),
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value if neg == "AFFIRMED" else ClinicalEventStatus.CURRENT.value,
                clinical_event_date=ev_dt,
                confidence=0.92,
            ))
            matched_line = True

        # --- L. Risk Factors & Social History (Category E — ONLY when explicitly documented; Scenario 8) ---
        if re.search(r"\b(smok(?:er|ing)|tobacco|alcohol|family\s+history)\b", low):
            neg = _detect_negation(line, low.find("smok") if "smok" in low else 0)
            if "non-smoker" in low or "nonsmoker" in low or "never smoked" in low:
                neg = NegationStatus.NEGATED.value
            facts.append(ExtractedFactDraft(
                master_category="E",
                fact_type="risk_factor",
                fact_label="Smoking / Social History",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                negation_status=neg,
                clinical_event_status=ClinicalEventStatus.HISTORICAL.value if "former" in low or "ex-" in low else ClinicalEventStatus.CURRENT.value,
                clinical_event_date=ev_dt,
                confidence=0.90,
            ))
            matched_line = True

        # --- M. Clinical Assessment & Diagnosis (Category K / D) ---
        diag_m = re.search(
            r"\b(acute\s+coronary\s+syndrome|acs|stemi|nstemi|myocardial\s+infarction|coronary\s+artery\s+disease|cad|heart\s+failure|hypertension|diabetes\s+mellitus|chronic\s+kidney\s+disease|ckd|dyslipidemia)\b",
            line,
            re.IGNORECASE,
        )
        if diag_m and not re.search(r"\b(chest\s+pain\s+since|breathlessness\s+present)\b", low):
            unc = _detect_uncertainty(line)
            neg = _detect_negation(line, diag_m.start())
            if unc == UncertaintyStatus.UNCERTAIN.value:
                d_status = ClinicalEventStatus.SUSPECTED.value
            elif re.search(r"\b(previous|prior|history\s+of|known\s+case|k/c/o|h/o)\b", low):
                d_status = ClinicalEventStatus.HISTORICAL.value
            else:
                d_status = ClinicalEventStatus.CONFIRMED.value
            cat = "D" if d_status == ClinicalEventStatus.HISTORICAL.value else "K"
            facts.append(ExtractedFactDraft(
                master_category=cat,
                fact_type="diagnosis",
                fact_label=diag_m.group(1).upper() if len(diag_m.group(1)) <= 6 else diag_m.group(1).title(),
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=diag_m.group(1),
                normalized_term=diag_m.group(1),
                clinical_event_status=d_status,
                negation_status=neg,
                uncertainty_status=unc,
                clinical_event_date=ev_dt,
                confidence=0.91,
            ))
            matched_line = True

        # --- N. Radiology / Imaging (Category J) ---
        if not matched_line and (page_category == "radiology_report" or re.search(r"\b(chest\s+x-?ray|cxr|ct\s+scan|mri|ultrasound|cardiomegaly|pulmonary\s+edema)\b", low)):
            facts.append(ExtractedFactDraft(
                master_category="J",
                fact_type="imaging",
                fact_label="Imaging Finding",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.CONFIRMED.value,
                clinical_event_date=ev_dt,
                confidence=0.88,
            ))
            matched_line = True

        # --- O. Specialist Consultations (Category P) ---
        if not matched_line and (page_category == "consultation_note" or re.search(r"\b(nephrology|endocrinology|pulmonology|neurology|gastroenterology)\s+(?:consult|opinion|review)\b", low)):
            facts.append(ExtractedFactDraft(
                master_category="P",
                fact_type="consultation",
                fact_label="Specialist Consultation",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.COMPLETED.value,
                clinical_event_date=ev_dt,
                confidence=0.88,
            ))
            matched_line = True

        # --- P. Compliance & Adherence (Category T) ---
        if not matched_line and re.search(r"\b(adherence|non-?adherence|compliance|non-?compliant|missed\s+doses?|stopped\s+taking)\b", low):
            facts.append(ExtractedFactDraft(
                master_category="T",
                fact_type="adherence",
                fact_label="Compliance / Adherence",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.CURRENT.value,
                clinical_event_date=ev_dt,
                confidence=0.89,
            ))
            matched_line = True

        # --- Q. Discharge / Follow-up Advice (Category U / V) ---
        if not matched_line and re.search(r"\b(follow[\s-]?up|discharge\s+advice|warning\s+signs|red\s+flags|return\s+to\s+er)\b", low):
            cat = "V" if "discharge" in low or "warning" in low else "U"
            facts.append(ExtractedFactDraft(
                master_category=cat,
                fact_type="plan",
                fact_label="Follow-up / Discharge Advice",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                clinical_event_status=ClinicalEventStatus.PLANNED.value,
                clinical_event_date=ev_dt,
                confidence=0.88,
            ))
            matched_line = True

        # --- W. Unclassified Preservation (Never discard clinical lines!) ---
        if not matched_line and len(line) >= 18 and not re.match(r"^(patient\s*name|mrn|uhid|date|page\s+\d+|hospital|department|author|role)\s*[:\-]", low):
            facts.append(ExtractedFactDraft(
                master_category="W",
                fact_type="unclassified",
                fact_label="Unclassified Note",
                original_text=line,
                page_number=page_number,
                char_start=start_idx,
                char_end=end_idx,
                evidence_type=evidence_type,
                original_value=line,
                extraction_status=ExtractionStatus.PARTIALLY_EXTRACTED.value,
                uncertainty_status=_detect_uncertainty(line),
                clinical_event_status=ClinicalEventStatus.UNKNOWN.value,
                clinical_event_date=ev_dt,
                confidence=0.65,
            ))

    return facts


def detect_duplicates_and_conflicts(existing_facts: List[Any], new_facts: List[Any]) -> List[Dict[str, Any]]:
    """
    Section 17 & Scenarios 5 & 6:
    - Same metric + same exam date (or both undated) + same numeric value across docs -> duplicate mention (preserve all sources).
    - Same metric + same exam date (or both undated) + DIFFERENT numeric value -> CONFLICT (flag for review, do NOT auto-resolve!).
    - Same metric + DIFFERENT exam dates -> separate chronological events (NOT automatic contradiction!).
    """
    conflicts_found: List[Dict[str, Any]] = []
    comparable_types = {"cardiac_investigation", "lab_result", "vital"}

    for nf in new_facts:
        if nf.fact_type not in comparable_types or not nf.original_value:
            continue
        nf_label = (nf.normalized_term or nf.fact_label or "").strip().lower()
        nf_date = nf.clinical_event_date.date() if nf.clinical_event_date else None
        nf_val = _parse_float(nf.normalized_value or nf.original_value)

        for ef in existing_facts:
            if ef.id == nf.id or ef.fact_type not in comparable_types:
                continue
            ef_label = (ef.normalized_term or ef.fact_label or "").strip().lower()
            if ef_label != nf_label or not nf_label:
                continue

            ef_date = ef.clinical_event_date.date() if ef.clinical_event_date else None
            ef_val = _parse_float(ef.normalized_value or ef.original_value)

            # Scenario 6: Different explicit measurement dates -> distinct longitudinal events, NOT conflict!
            if nf_date is not None and ef_date is not None and nf_date != ef_date:
                continue

            if nf_val is not None and ef_val is not None:
                if abs(nf_val - ef_val) < 1e-6:
                    # Repeated documentation of same event
                    grp = ef.duplicate_group_id or f"DUP-{uuid.uuid4().hex[:8]}"
                    ef.duplicate_group_id = grp
                    nf.duplicate_group_id = grp
                    nf.is_duplicate_mention = True
                else:
                    # Scenario 5: Conflicting values for same exam date
                    c_grp = ef.conflict_group_id or f"CONF-{uuid.uuid4().hex[:8]}"
                    detail = {
                        "metric": nf.fact_label,
                        "values": [
                            {"fact_id": ef.id, "document_id": ef.document_id, "value": ef.original_value, "unit": ef.original_unit},
                            {"fact_id": nf.id, "document_id": nf.document_id, "value": nf.original_value, "unit": nf.original_unit},
                        ],
                        "exam_date": str(nf_date) if nf_date else "same_or_unspecified",
                        "message": f"Conflicting {nf.fact_label} values ({ef.original_value} vs {nf.original_value}) detected across documents. Routed for physician review.",
                    }
                    ef.conflict_group_id = c_grp
                    ef.is_conflicting = True
                    ef.conflict_details = detail
                    nf.conflict_group_id = c_grp
                    nf.is_conflicting = True
                    nf.conflict_details = detail
                    conflicts_found.append(detail)
    return conflicts_found


def _parse_float(val: Optional[str]) -> Optional[float]:
    if not val:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(val))
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None
