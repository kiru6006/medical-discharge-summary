import pytest
from app.services.document_service import DocumentService
from agents.nodes.node_01_pii_strip import safe_strip_pii


def test_document_verification_gate_rejection():
    # Less than 50 characters
    is_valid, reason = DocumentService.verify_extracted_text("Short text")
    assert is_valid is False
    assert "under 50 characters" in reason.lower()

    # Gibberish without medical terms
    gibberish = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
    is_valid, reason = DocumentService.verify_extracted_text(gibberish)
    assert is_valid is False
    assert "medical content" in reason.lower()


def test_document_verification_gate_success():
    valid_clinical_text = """
    APOLLO HOSPITALS - DEPARTMENT OF CARDIOLOGY
    Patient presented with acute chest pain and diaphoresis.
    ECG showed ST elevation in anterior leads V1-V4.
    Troponin I: 3.4 ng/mL (High). Echo LVEF: 40%.
    Started on Aspirin 75mg, Ticagrelor 90mg, Atorvastatin 80mg.
    Coronary Angiography revealed LAD 95% stenosis. Drug-Eluting Stent placed.
    """
    is_valid, reason = DocumentService.verify_extracted_text(valid_clinical_text)
    assert is_valid is True
    assert reason == "Passed"


def test_safe_pii_stripping_preserves_clinical_data():
    clinical_narrative = """
    Patient Rajesh Kumar (MRN-2026-0042), 58 years old male, phone +91 9876543210,
    was admitted on 12/05/2026 for Acute Anterior Wall STEMI.
    Vitals on admission: BP 140/90 mmHg, HR 88 bpm.
    Labs: Troponin I was 4.5 ng/mL on 12/05/2026.
    Echo showed EF 38%. Prescribed Ecosprin 75mg OD and Atorva 80mg HS.
    """
    sanitized, pii_map = safe_strip_pii(
        clinical_narrative,
        patient_demographics={"name": "Rajesh Kumar", "mrn": "MRN-2026-0042", "phone": "+91 9876543210"}
    )

    # Patient name and phone should be stripped
    assert "Rajesh Kumar" not in sanitized or "[PATIENT_NAME]" in sanitized
    assert "+91 9876543210" not in sanitized or "[PATIENT_PHONE]" in sanitized or "[PHONE" in sanitized

    # Clinical data, dates, medications MUST be preserved
    assert "58" in sanitized or "years old" in sanitized
    assert "140/90" in sanitized
    assert "4.5" in sanitized
    assert "Troponin" in sanitized
    assert "38%" in sanitized or "38" in sanitized
    assert "Ecosprin" in sanitized
    assert "Atorva" in sanitized

