"""
Node 3.5: Deterministic Lab Validation Layer (v2.3 / v2.4).
Validates extracted laboratory values without LLM overhead:
- Physiological sanity limits
- Decimal point OCR error detection (e.g. 132 g/dL -> 13.2)
- Reference range discrepancy checks
- Duplicate test deduplication
- Cardiology expected panel completeness checks
"""

import logging
from typing import Any, Dict, List, Optional
from app.config.lab_reference import (
    SANITY_RANGES,
    STANDARD_REFERENCE_RANGES,
    CARDIOLOGY_EXPECTED_PANELS,
    standardize_test_name,
    normalize_unit,
    get_category_for_test,
)

logger = logging.getLogger(__name__)


class LabValidationResult:
    def __init__(self):
        self.validated_labs: List[Dict[str, Any]] = []
        self.warnings: List[str] = []
        self.missing_expected_tests: List[str] = []
        self.possible_extraction_errors: List[Dict[str, Any]] = []


def validate_and_enrich_labs(
    raw_lab_results: List[Dict[str, Any]],
    patient_gender: Optional[str] = "male"
) -> LabValidationResult:
    """
    Deterministically validate, normalize, and check lab results.
    """
    result = LabValidationResult()
    seen_tests: Dict[str, Dict[str, Any]] = {}

    for lab in raw_lab_results:
        raw_name = lab.get("test_name", "")
        if not raw_name:
            continue

        std_name = lab.get("standardized_name") or standardize_test_name(raw_name)
        category = lab.get("category") or get_category_for_test(std_name)
        raw_unit = lab.get("unit", "")
        std_unit = lab.get("standardized_unit") or normalize_unit(raw_unit)

        val = lab.get("value")
        val_numeric = lab.get("value_numeric")

        # Attempt to parse numeric if not already parsed
        if val_numeric is None and val is not None:
            try:
                # Clean up any trailing chars or commas
                cleaned_str = str(val).replace(",", "").strip()
                val_numeric = float(cleaned_str)
            except (ValueError, TypeError):
                val_numeric = None

        ref_text = lab.get("reference_range_text")
        ref_low = lab.get("reference_low")
        ref_high = lab.get("reference_high")
        confidence = float(lab.get("confidence", 1.0))
        flag_as_printed = lab.get("flag_as_printed")

        item_warnings: List[str] = []

        # 1. Fallback Reference Range if missing
        if ref_low is None and ref_high is None:
            fallback = STANDARD_REFERENCE_RANGES.get(std_name)
            if fallback:
                gender_key = "female" if str(patient_gender).lower().startswith("f") else "male"
                bounds = fallback.get(gender_key) or fallback.get("default")
                if bounds:
                    ref_low, ref_high = bounds
                    ref_text = f"{ref_low} - {ref_high} (standard fallback)"
                    if not std_unit:
                        std_unit = fallback.get("unit", "")

        # 2. Decimal Point Error Heuristic (e.g. Hb = 132 -> 13.2, Creatinine = 14 -> 1.4)
        if val_numeric is not None:
            sanity_bound = SANITY_RANGES.get(std_name)
            if sanity_bound:
                s_min, s_max = sanity_bound
                if val_numeric < s_min or val_numeric > s_max:
                    # Check if val / 10 or val / 100 falls into sanity
                    if s_min <= (val_numeric / 10.0) <= s_max:
                        warning_msg = (
                            f"[VERIFY: {std_name} value {val_numeric} {std_unit} seems unlikely — "
                            f"possible missing decimal point ({val_numeric / 10.0}?). Check source document]"
                        )
                        item_warnings.append(warning_msg)
                        result.warnings.append(warning_msg)
                        result.possible_extraction_errors.append({
                            "test_name": std_name,
                            "value": val_numeric,
                            "suggested": val_numeric / 10.0,
                            "reason": "decimal_point_anomaly"
                        })
                    else:
                        warning_msg = (
                            f"[VERIFY: {std_name} value {val_numeric} {std_unit} outside physiological range "
                            f"({s_min}-{s_max}). Check source document]"
                        )
                        item_warnings.append(warning_msg)
                        result.warnings.append(warning_msg)
                        result.possible_extraction_errors.append({
                            "test_name": std_name,
                            "value": val_numeric,
                            "reason": "out_of_sanity_range"
                        })

        # 3. Independent Abnormality Calculation
        is_abnormal = False
        abnormality_dir = "normal"
        clinical_sig = "normal"

        if val_numeric is not None and (ref_low is not None or ref_high is not None):
            if ref_high is not None and val_numeric > ref_high:
                is_abnormal = True
                abnormality_dir = "high"
                clinical_sig = "abnormal"
                # Check for critical high
                fallback = STANDARD_REFERENCE_RANGES.get(std_name, {})
                crit_high = fallback.get("critical_high")
                if crit_high is not None and val_numeric >= crit_high:
                    abnormality_dir = "critical_high"
                    clinical_sig = "critical"
                elif ref_high > 0 and val_numeric >= (2.0 * ref_high):
                    abnormality_dir = "critical_high"
                    clinical_sig = "critical"
            elif ref_low is not None and val_numeric < ref_low:
                is_abnormal = True
                abnormality_dir = "low"
                clinical_sig = "abnormal"
                fallback = STANDARD_REFERENCE_RANGES.get(std_name, {})
                crit_low = fallback.get("critical_low")
                if crit_low is not None and val_numeric <= crit_low:
                    abnormality_dir = "critical_low"
                    clinical_sig = "critical"

        # 4. Reference Range Discrepancy Check
        if flag_as_printed:
            printed_flag_upper = str(flag_as_printed).upper()
            if printed_flag_upper in ("H", "HH", "*", "A") and not is_abnormal:
                item_warnings.append(
                    f"Report marked {std_name} as {flag_as_printed}, but value {val_numeric} is within reference range ({ref_low}-{ref_high})."
                )
            elif printed_flag_upper in ("L", "LL") and not is_abnormal:
                item_warnings.append(
                    f"Report marked {std_name} as {flag_as_printed}, but value {val_numeric} is within reference range ({ref_low}-{ref_high})."
                )

        validated_item = {
            "test_name": raw_name,
            "standardized_name": std_name,
            "category": category,
            "value": val if val is not None else val_numeric,
            "value_numeric": val_numeric,
            "unit": raw_unit,
            "standardized_unit": std_unit,
            "reference_range_text": ref_text,
            "reference_low": ref_low,
            "reference_high": ref_high,
            "is_abnormal": is_abnormal,
            "abnormality_direction": abnormality_dir,
            "flag_as_printed": flag_as_printed,
            "clinical_significance": clinical_sig,
            "confidence": confidence,
            "item_warnings": item_warnings,
            "source_document_id": lab.get("source_document_id"),
            "source_file_name": lab.get("source_file_name"),
        }

        # 5. Duplicate Detection & Deduplication (keep higher confidence)
        if std_name in seen_tests:
            prev_item = seen_tests[std_name]
            if confidence > prev_item.get("confidence", 0.0):
                seen_tests[std_name] = validated_item
        else:
            seen_tests[std_name] = validated_item

    result.validated_labs = list(seen_tests.values())

    # 6. Cardiology Expected Panel Completeness Check
    extracted_std_names = set(seen_tests.keys())
    missing_tests: List[str] = []

    for panel_name, expected_list in CARDIOLOGY_EXPECTED_PANELS.items():
        for test in expected_list:
            if test not in extracted_std_names:
                missing_tests.append(f"{test} ({panel_name})")

    result.missing_expected_tests = missing_tests
    return result
