import pytest
from app.config.lab_reference import (
    standardize_test_name,
    normalize_test_name,
    normalize_unit,
    STANDARD_REFERENCE_RANGES,
    SANITY_RANGES,
)
from agents.nodes.node_03_5_validate import (
    validate_and_enrich_labs,
    LabValidationResult,
)


def test_test_name_normalization():
    assert normalize_test_name("Haemoglobin") == "Hemoglobin"
    assert normalize_test_name("Hb") == "Hemoglobin"
    assert normalize_test_name("S. Creatinine") == "Creatinine"
    assert normalize_test_name("Total Cholesterol") == "Total Cholesterol"
    assert normalize_test_name("Glycosylated Hemoglobin") == "HbA1c"


def test_unit_normalization():
    assert normalize_unit("ug/l") == "ng/mL"
    assert normalize_unit("mg/dl") == "mg/dL"
    assert normalize_unit("meq/l") == "mEq/L"
    assert normalize_unit("pg/ml") == "pg/mL"


def test_ocr_decimal_anomaly_detection():
    # 132 g/dL Hemoglobin should trigger decimal point anomaly warning
    raw_labs = [{
        "test_name": "Hemoglobin",
        "value": "132",
        "unit": "g/dL"
    }]
    result = validate_and_enrich_labs(raw_labs)
    assert len(result.warnings) > 0
    assert any("missing decimal point" in w.lower() for w in result.warnings)


def test_classify_abnormality():
    # Troponin I of 3.4 ng/mL with ref high 0.04
    raw_labs = [
        {
            "test_name": "Troponin I",
            "value": 3.4,
            "unit": "ng/mL",
            "reference_low": 0.0,
            "reference_high": 0.04,
        },
        {
            "test_name": "Potassium",
            "value": 2.8,
            "unit": "mEq/L",
            "reference_low": 3.5,
            "reference_high": 5.0,
        },
        {
            "test_name": "Sodium",
            "value": 140.0,
            "unit": "mEq/L",
            "reference_low": 135.0,
            "reference_high": 145.0,
        }
    ]
    result = validate_and_enrich_labs(raw_labs)
    assert len(result.validated_labs) == 3

    trop = next(l for l in result.validated_labs if l["standardized_name"] == "Troponin I")
    assert trop["is_abnormal"] is True
    assert trop["abnormality_direction"] in ("high", "critical_high")
    assert trop["clinical_significance"] in ("critical", "abnormal")

    k = next(l for l in result.validated_labs if l["standardized_name"] == "Potassium")
    assert k["is_abnormal"] is True
    assert k["abnormality_direction"] in ("low", "critical_low")

    na = next(l for l in result.validated_labs if l["standardized_name"] == "Sodium")
    assert na["is_abnormal"] is False
    assert na["abnormality_direction"] == "normal"


def test_deterministic_lab_validation_pipeline():
    raw_labs = [
        {
            "test_name": "Troponin I",
            "value": "3.4",
            "unit": "ug/L",
            "reference_high": 0.04,
            "flag_as_printed": "High",
        },
        {
            "test_name": "S. Creatinine",
            "value": "1.2",
            "unit": "mg/dL",
            "reference_low": 0.7,
            "reference_high": 1.2,
            "flag_as_printed": "Normal",
        },
        {
            "test_name": "Haemoglobin",
            "value": "13.8",
            "unit": "g/dL",
            "reference_low": 13.0,
            "reference_high": 17.0,
        },
        {
            "test_name": "Potassium",
            "value": "4.1",
            "unit": "mEq/L",
        }
    ]

    result = validate_and_enrich_labs(raw_labs)

    assert len(result.validated_labs) == 4
    # Troponin validation
    trop = next(l for l in result.validated_labs if l["standardized_name"] == "Troponin I")
    assert trop["standardized_unit"] == "ng/mL"
    assert trop["is_abnormal"] is True
    assert trop["category"] in ("Cardiac", "Cardiac Markers")

    # Creatinine validation
    creat = next(l for l in result.validated_labs if l["standardized_name"] == "Creatinine")
    assert creat["value_numeric"] == 1.2
    assert creat["category"] in ("Renal Function", "RFT")

    # Hemoglobin validation
    hb = next(l for l in result.validated_labs if l["standardized_name"] == "Hemoglobin")
    assert hb["value_numeric"] == 13.8
    assert hb["is_abnormal"] is False
    assert hb["category"] == "CBC"



