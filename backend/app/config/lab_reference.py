"""
Standardized Indian Cardiology Lab Test Configuration & Reference Norms.
Provides test name mapping, unit normalizations, fallback reference ranges,
sanity boundary checks, and expected cardiology diagnostic panels.
"""

from typing import Optional, Tuple, Dict, Any

# Maps Indian regional, lab-specific and typographical test name variants to standard clinical names
TEST_NAME_MAP: Dict[str, str] = {
    # CBC
    "Haemoglobin": "Hemoglobin",
    "Hb": "Hemoglobin",
    "HGB": "Hemoglobin",
    "Total WBC Count": "WBC",
    "TLC": "WBC",
    "Total Leucocyte Count": "WBC",
    "WBC Count": "WBC",
    "Platelet Count": "Platelets",
    "PLT": "Platelets",
    "Thrombocyte Count": "Platelets",
    "RBC Count": "RBC",
    "Erythrocyte Count": "RBC",
    "PCV": "Hematocrit",
    "HCT": "Hematocrit",
    "Packed Cell Volume": "Hematocrit",
    "ESR": "ESR",
    "Erythrocyte Sedimentation Rate": "ESR",
    "MCV": "MCV",
    "MCH": "MCH",
    "MCHC": "MCHC",
    "RDW": "RDW",
    "RDW-CV": "RDW",
    "RDW-SD": "RDW",
    "Neutrophils": "Neutrophils",
    "Lymphocytes": "Lymphocytes",
    "Eosinophils": "Eosinophils",
    "Monocytes": "Monocytes",
    "Basophils": "Basophils",
    
    # Blood Glucose & Diabetes
    "Blood Sugar Fasting": "Fasting Glucose",
    "FBS": "Fasting Glucose",
    "Fasting Blood Sugar": "Fasting Glucose",
    "Fasting Plasma Glucose": "Fasting Glucose",
    "Blood Sugar PP": "Postprandial Glucose",
    "PPBS": "Postprandial Glucose",
    "Post Prandial Blood Sugar": "Postprandial Glucose",
    "Blood Sugar Random": "Random Glucose",
    "GRBS": "Random Glucose",
    "RBS": "Random Glucose",
    "HbA1c": "HbA1c",
    "Glycated Hemoglobin": "HbA1c",
    "Glycosylated Hemoglobin": "HbA1c",
    
    # Renal Function (RFT)
    "S. Creatinine": "Creatinine",
    "Serum Creatinine": "Creatinine",
    "Creatinine - Serum": "Creatinine",
    "Blood Urea": "BUN",
    "Blood Urea Nitrogen": "BUN",
    "Urea": "BUN",
    "S. Uric Acid": "Uric Acid",
    "Serum Uric Acid": "Uric Acid",
    "eGFR": "eGFR",
    "Estimated GFR": "eGFR",
    
    # Liver Function (LFT)
    "SGOT": "AST",
    "AST (SGOT)": "AST",
    "Aspartate Aminotransferase": "AST",
    "SGOT/AST": "AST",
    "SGPT": "ALT",
    "ALT (SGPT)": "ALT",
    "Alanine Aminotransferase": "ALT",
    "SGPT/ALT": "ALT",
    "Alkaline Phosphatase": "ALP",
    "ALP": "ALP",
    "Total Bilirubin": "Bilirubin Total",
    "S. Bilirubin Total": "Bilirubin Total",
    "Direct Bilirubin": "Bilirubin Direct",
    "Indirect Bilirubin": "Bilirubin Indirect",
    "Total Protein": "Total Protein",
    "S. Albumin": "Albumin",
    "Serum Albumin": "Albumin",
    "A/G Ratio": "Albumin/Globulin Ratio",
    "GGT": "GGT",
    "Gamma GT": "GGT",
    
    # Lipid Profile
    "Total Cholesterol": "Total Cholesterol",
    "S. Cholesterol": "Total Cholesterol",
    "TC": "Total Cholesterol",
    "Triglycerides": "Triglycerides",
    "TG": "Triglycerides",
    "HDL Cholesterol": "HDL",
    "HDL-C": "HDL",
    "HDL": "HDL",
    "LDL Cholesterol": "LDL",
    "LDL-C": "LDL",
    "LDL": "LDL",
    "VLDL Cholesterol": "VLDL",
    "VLDL": "VLDL",
    "TC/HDL Ratio": "TC/HDL Ratio",
    "LDL/HDL Ratio": "LDL/HDL Ratio",
    
    # Electrolytes
    "Sodium": "Sodium",
    "Na+": "Sodium",
    "S. Sodium": "Sodium",
    "Serum Sodium": "Sodium",
    "Potassium": "Potassium",
    "K+": "Potassium",
    "S. Potassium": "Potassium",
    "Serum Potassium": "Potassium",
    "Chloride": "Chloride",
    "Cl-": "Chloride",
    "S. Chloride": "Chloride",
    "Calcium": "Calcium",
    "S. Calcium": "Calcium",
    "Serum Calcium": "Calcium",
    "Phosphorus": "Phosphorus",
    "S. Phosphorus": "Phosphorus",
    "Magnesium": "Magnesium",
    "S. Magnesium": "Magnesium",
    
    # Thyroid
    "T3": "T3",
    "Total T3": "T3",
    "Triiodothyronine": "T3",
    "T4": "T4",
    "Total T4": "T4",
    "Thyroxine": "T4",
    "TSH": "TSH",
    "Thyroid Stimulating Hormone": "TSH",
    "Free T3": "Free T3",
    "FT3": "Free T3",
    "Free T4": "Free T4",
    "FT4": "Free T4",
    
    # Cardiac Biomarkers
    "Troponin I": "Troponin I",
    "Trop I": "Troponin I",
    "Troponin T": "Troponin T",
    "Trop T": "Troponin T",
    "hs-Troponin": "hs-Troponin",
    "High Sensitivity Troponin": "hs-Troponin",
    "hs-cTnI": "hs-Troponin",
    "hs-cTnT": "hs-Troponin",
    "CK-MB": "CK-MB",
    "CPK-MB": "CK-MB",
    "Total CPK": "CPK",
    "BNP": "BNP",
    "NT-proBNP": "NT-proBNP",
    "Pro BNP": "NT-proBNP",
    "D-Dimer": "D-Dimer",
    
    # Coagulation
    "PT": "PT",
    "Prothrombin Time": "PT",
    "INR": "INR",
    "PT/INR": "INR",
    "aPTT": "aPTT",
    "APTT": "aPTT",
    "Fibrinogen": "Fibrinogen",
    
    # Iron & Vitamins
    "S. Iron": "Iron",
    "Serum Iron": "Iron",
    "TIBC": "TIBC",
    "Ferritin": "Ferritin",
    "S. Ferritin": "Ferritin",
    "Transferrin Saturation": "Transferrin Saturation",
    "Vitamin D": "Vitamin D",
    "25-OH Vitamin D": "Vitamin D",
    "Vitamin B12": "Vitamin B12",
    "Folate": "Folate",
    "Folic Acid": "Folate",
    
    # Inflammatory
    "CRP": "CRP",
    "hs-CRP": "hs-CRP",
    "High Sensitivity CRP": "hs-CRP"
}

# Unit normalizations across Indian lab formats
UNIT_NORMALIZATION: Dict[str, str] = {
    "gm/dL": "g/dL",
    "gm%": "g/dL",
    "g%": "g/dL",
    "g/dl": "g/dL",
    "g/dL": "g/dL",
    "thou/uL": "x10³/µL",
    "thou/cumm": "x10³/µL",
    "lakhs/cumm": "x10⁵/µL",
    "lakhs/uL": "x10⁵/µL",
    "cells/cumm": "cells/µL",
    "cells/uL": "cells/µL",
    "/cumm": "cells/µL",
    "mill/cumm": "x10⁶/µL",
    "mil/uL": "x10⁶/µL",
    "mg/dl": "mg/dL",
    "mg/DL": "mg/dL",
    "mg/dL": "mg/dL",
    "umol/L": "µmol/L",
    "mIU/mL": "mIU/mL",
    "uIU/mL": "µIU/mL",
    "ug/l": "ng/mL",
    "ug/L": "ng/mL",
    "µg/l": "ng/mL",
    "µg/L": "ng/mL",
    "ng/mL": "ng/mL",
    "ng/ml": "ng/mL",
    "pg/mL": "pg/mL",
    "pg/ml": "pg/mL",
    "mmol/L": "mmol/L",
    "mEq/L": "mEq/L",
    "meq/l": "mEq/L",
    "meq/L": "mEq/L",
    "U/L": "U/L",
    "u/l": "U/L",
    "IU/L": "IU/L",
    "seconds": "sec",
    "sec": "sec",
    "mm/hr": "mm/hr",
    "mm/1st hr": "mm/hr",
    "%": "%",
}

# Fallback reference ranges when report omits them
STANDARD_REFERENCE_RANGES: Dict[str, Dict[str, Any]] = {
    "Hemoglobin": {
        "unit": "g/dL",
        "male": (13.0, 17.0),
        "female": (12.0, 15.0),
        "default": (12.0, 17.0),
        "critical_low": 7.0,
        "critical_high": 20.0,
    },
    "WBC": {
        "unit": "cells/µL",
        "default": (4000, 11000),
        "critical_low": 2000,
        "critical_high": 30000,
    },
    "Platelets": {
        "unit": "cells/µL",
        "default": (150000, 450000),
        "critical_low": 50000,
        "critical_high": 1000000,
    },
    "Creatinine": {
        "unit": "mg/dL",
        "male": (0.7, 1.3),
        "female": (0.6, 1.1),
        "default": (0.6, 1.2),
        "critical_high": 3.0,
    },
    "BUN": {
        "unit": "mg/dL",
        "default": (7.0, 20.0),
        "critical_high": 60.0,
    },
    "Sodium": {
        "unit": "mEq/L",
        "default": (135.0, 145.0),
        "critical_low": 120.0,
        "critical_high": 155.0,
    },
    "Potassium": {
        "unit": "mEq/L",
        "default": (3.5, 5.0),
        "critical_low": 2.8,
        "critical_high": 6.0,
    },
    "Chloride": {
        "unit": "mEq/L",
        "default": (96.0, 106.0),
    },
    "Calcium": {
        "unit": "mg/dL",
        "default": (8.5, 10.5),
        "critical_low": 6.5,
        "critical_high": 13.0,
    },
    "Magnesium": {
        "unit": "mg/dL",
        "default": (1.7, 2.4),
        "critical_low": 1.0,
        "critical_high": 4.0,
    },
    "Fasting Glucose": {
        "unit": "mg/dL",
        "default": (70.0, 100.0),
        "critical_low": 50.0,
        "critical_high": 350.0,
    },
    "Postprandial Glucose": {
        "unit": "mg/dL",
        "default": (70.0, 140.0),
        "critical_high": 350.0,
    },
    "Random Glucose": {
        "unit": "mg/dL",
        "default": (70.0, 140.0),
        "critical_high": 350.0,
    },
    "HbA1c": {
        "unit": "%",
        "default": (4.0, 5.6),
        "critical_high": 10.0,
    },
    "Total Cholesterol": {
        "unit": "mg/dL",
        "default": (125.0, 200.0),
    },
    "LDL": {
        "unit": "mg/dL",
        "default": (50.0, 100.0),
        "critical_high": 190.0,
    },
    "HDL": {
        "unit": "mg/dL",
        "male": (40.0, 60.0),
        "female": (50.0, 70.0),
        "default": (40.0, 60.0),
    },
    "Triglycerides": {
        "unit": "mg/dL",
        "default": (50.0, 150.0),
        "critical_high": 500.0,
    },
    "AST": {
        "unit": "U/L",
        "default": (10.0, 40.0),
        "critical_high": 200.0,
    },
    "ALT": {
        "unit": "U/L",
        "default": (10.0, 45.0),
        "critical_high": 200.0,
    },
    "ALP": {
        "unit": "U/L",
        "default": (44.0, 147.0),
    },
    "Bilirubin Total": {
        "unit": "mg/dL",
        "default": (0.2, 1.2),
        "critical_high": 3.0,
    },
    "Troponin I": {
        "unit": "ng/mL",
        "default": (0.0, 0.04),
        "critical_high": 0.1,
    },
    "Troponin T": {
        "unit": "ng/mL",
        "default": (0.0, 0.01),
        "critical_high": 0.05,
    },
    "hs-Troponin": {
        "unit": "pg/mL",
        "default": (0.0, 14.0),
        "critical_high": 50.0,
    },
    "CK-MB": {
        "unit": "U/L",
        "default": (0.0, 25.0),
        "critical_high": 50.0,
    },
    "BNP": {
        "unit": "pg/mL",
        "default": (0.0, 100.0),
        "critical_high": 400.0,
    },
    "NT-proBNP": {
        "unit": "pg/mL",
        "default": (0.0, 125.0),
        "critical_high": 900.0,
    },
    "PT": {
        "unit": "sec",
        "default": (11.0, 13.5),
        "critical_high": 20.0,
    },
    "INR": {
        "unit": "",
        "default": (0.8, 1.2),
        "critical_high": 3.5,
    },
    "TSH": {
        "unit": "µIU/mL",
        "default": (0.4, 4.2),
        "critical_high": 10.0,
    },
}

# Physiological sanity ranges to detect OCR / parsing glitches
SANITY_RANGES: Dict[str, Tuple[float, float]] = {
    "Hemoglobin": (2.0, 25.0),
    "WBC": (500.0, 500000.0),
    "Platelets": (5000.0, 2000000.0),
    "RBC": (1.0, 9.0),
    "Hematocrit": (10.0, 75.0),
    "Creatinine": (0.1, 30.0),
    "BUN": (1.0, 250.0),
    "Uric Acid": (0.5, 25.0),
    "Sodium": (100.0, 180.0),
    "Potassium": (1.0, 10.0),
    "Chloride": (60.0, 140.0),
    "Calcium": (3.0, 20.0),
    "Magnesium": (0.5, 8.0),
    "Fasting Glucose": (20.0, 1000.0),
    "Postprandial Glucose": (20.0, 1000.0),
    "Random Glucose": (20.0, 1000.0),
    "HbA1c": (3.0, 20.0),
    "Total Cholesterol": (30.0, 800.0),
    "Triglycerides": (20.0, 2500.0),
    "HDL": (5.0, 150.0),
    "LDL": (10.0, 600.0),
    "AST": (1.0, 5000.0),
    "ALT": (1.0, 5000.0),
    "ALP": (10.0, 2500.0),
    "Bilirubin Total": (0.05, 40.0),
    "Albumin": (0.5, 7.0),
    "Total Protein": (1.0, 15.0),
    "Troponin I": (0.0, 1000.0),
    "Troponin T": (0.0, 500.0),
    "hs-Troponin": (0.0, 50000.0),
    "CK-MB": (0.1, 1000.0),
    "BNP": (1.0, 10000.0),
    "NT-proBNP": (5.0, 50000.0),
    "PT": (5.0, 120.0),
    "INR": (0.4, 15.0),
    "aPTT": (10.0, 180.0),
    "TSH": (0.01, 150.0),
}

# Mapping of standard test names to clinical category panels
CATEGORY_MAP: Dict[str, str] = {
    "Troponin I": "Cardiac",
    "Troponin T": "Cardiac",
    "hs-Troponin": "Cardiac",
    "CK-MB": "Cardiac",
    "CPK": "Cardiac",
    "BNP": "Cardiac",
    "NT-proBNP": "Cardiac",
    "D-Dimer": "Cardiac",
    
    "Hemoglobin": "CBC",
    "WBC": "CBC",
    "Platelets": "CBC",
    "RBC": "CBC",
    "Hematocrit": "CBC",
    "ESR": "CBC",
    "MCV": "CBC",
    "MCH": "CBC",
    "MCHC": "CBC",
    "RDW": "CBC",
    "Neutrophils": "CBC",
    "Lymphocytes": "CBC",
    "Eosinophils": "CBC",
    "Monocytes": "CBC",
    "Basophils": "CBC",
    
    "Creatinine": "RFT",
    "BUN": "RFT",
    "Uric Acid": "RFT",
    "eGFR": "RFT",
    
    "AST": "LFT",
    "ALT": "LFT",
    "ALP": "LFT",
    "Bilirubin Total": "LFT",
    "Bilirubin Direct": "LFT",
    "Bilirubin Indirect": "LFT",
    "Total Protein": "LFT",
    "Albumin": "LFT",
    "Albumin/Globulin Ratio": "LFT",
    "GGT": "LFT",
    
    "Total Cholesterol": "Lipid",
    "Triglycerides": "Lipid",
    "HDL": "Lipid",
    "LDL": "Lipid",
    "VLDL": "Lipid",
    "TC/HDL Ratio": "Lipid",
    "LDL/HDL Ratio": "Lipid",
    
    "Sodium": "Electrolytes",
    "Potassium": "Electrolytes",
    "Chloride": "Electrolytes",
    "Calcium": "Electrolytes",
    "Phosphorus": "Electrolytes",
    "Magnesium": "Electrolytes",
    
    "TSH": "Thyroid",
    "T3": "Thyroid",
    "T4": "Thyroid",
    "Free T3": "Thyroid",
    "Free T4": "Thyroid",
    
    "PT": "Coagulation",
    "INR": "Coagulation",
    "aPTT": "Coagulation",
    "Fibrinogen": "Coagulation",
    
    "Fasting Glucose": "Diabetes",
    "Postprandial Glucose": "Diabetes",
    "Random Glucose": "Diabetes",
    "HbA1c": "Diabetes",
    
    "Iron": "Iron",
    "TIBC": "Iron",
    "Ferritin": "Iron",
    "Transferrin Saturation": "Iron",
    
    "Vitamin D": "Other",
    "Vitamin B12": "Other",
    "Folate": "Other",
    "CRP": "Other",
    "hs-CRP": "Other"
}

# Panels a cardiologist expects to evaluate
CARDIOLOGY_EXPECTED_PANELS: Dict[str, list[str]] = {
    "Cardiac Markers": ["Troponin I", "CK-MB", "BNP"],
    "Renal Function": ["Creatinine", "BUN"],
    "Electrolytes": ["Sodium", "Potassium", "Magnesium"],
    "CBC": ["Hemoglobin", "WBC", "Platelets"],
    "Coagulation": ["PT", "INR"],
    "Metabolic & Lipid": ["Fasting Glucose", "HbA1c", "Total Cholesterol", "LDL", "HDL", "Triglycerides"],
    "Liver & Thyroid": ["AST", "ALT", "TSH"]
}


def standardize_test_name(raw_name: str) -> str:
    """Map raw printed lab test name to standard clinical name."""
    if not raw_name:
        return ""
    cleaned = raw_name.strip()
    if cleaned in TEST_NAME_MAP:
        return TEST_NAME_MAP[cleaned]
    # Case-insensitive check
    lower_map = {k.lower(): v for k, v in TEST_NAME_MAP.items()}
    if cleaned.lower() in lower_map:
        return lower_map[cleaned.lower()]
    return cleaned


def normalize_test_name(raw_name: str) -> str:
    """Alias for standardize_test_name."""
    return standardize_test_name(raw_name)


def normalize_unit(raw_unit: str) -> str:
    """Normalize unit string."""
    if not raw_unit:
        return ""
    cleaned = raw_unit.strip()
    if cleaned in UNIT_NORMALIZATION:
        return UNIT_NORMALIZATION[cleaned]
    lower_map = {k.lower(): v for k, v in UNIT_NORMALIZATION.items()}
    if cleaned.lower() in lower_map:
        return lower_map[cleaned.lower()]
    return cleaned


def get_category_for_test(standard_name: str) -> str:
    """Return clinical category panel for standard test name."""
    return CATEGORY_MAP.get(standard_name, "Other")

