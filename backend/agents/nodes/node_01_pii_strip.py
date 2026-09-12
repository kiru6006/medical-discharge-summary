import re
import logging
from app.models.schemas import PatientResponse
from agents.workflows.state import DischargeWorkflowState

logger = logging.getLogger(__name__)


def node_01_pii_strip(state: DischargeWorkflowState) -> dict:
    """Node 1: Safe Deterministic PII Stripper.
    Replaces patient name, MRN, phone, Aadhaar, address with anonymized tokens before LLM calls.
    PRESERVES: Doctor names, hospital names, dates, ages, clinical numbers, lab values, dosages.
    """
    raw_texts = state.get("raw_texts", [])
    demo = state.get("patient_demographics", {})

    pii_map: dict[str, str] = {}
    sanitized_texts: list[str] = []
    pii_items_stripped: list[str] = []

    # Map known patient demographic values
    if demo.get("name"):
        pii_map["[PATIENT_NAME]"] = demo["name"]
    if demo.get("mrn"):
        pii_map["[PATIENT_MRN]"] = demo["mrn"]
    if demo.get("phone"):
        pii_map["[PATIENT_PHONE]"] = demo["phone"]
    if demo.get("email"):
        pii_map["[PATIENT_EMAIL]"] = demo["email"]
    if demo.get("address"):
        pii_map["[PATIENT_ADDRESS]"] = demo["address"]
    if demo.get("emergency_contact_name"):
        pii_map["[EMERGENCY_CONTACT_NAME]"] = demo["emergency_contact_name"]
    if demo.get("emergency_contact_phone"):
        pii_map["[EMERGENCY_CONTACT_PHONE]"] = demo["emergency_contact_phone"]

    # Regex patterns for Indian Aadhaar and phone numbers (strict 10-12 digits)
    aadhaar_pattern = re.compile(r"\b\d{4}[-\s]\d{4}[-\s]\d{4}\b")
    phone_pattern = re.compile(r"\b(?:\+91[-\s]?)?[6789]\d{9}\b")

    for idx, text in enumerate(raw_texts):
        initial_len = len(text)
        sanitized = text

        # Replace known demographic strings
        for placeholder, original in pii_map.items():
            if original and len(original.strip()) > 2:
                count = len(re.findall(re.escape(original), sanitized, flags=re.IGNORECASE))
                if count > 0:
                    pii_items_stripped.append(f"{placeholder}: {count} occurrences")
                    sanitized = re.sub(re.escape(original), placeholder, sanitized, flags=re.IGNORECASE)

        # Regex replace generic patterns
        for match in aadhaar_pattern.finditer(sanitized):
            val = match.group(0)
            token = f"[AADHAAR_{idx+1}]"
            pii_map[token] = val
            pii_items_stripped.append(f"{token} stripped")
            sanitized = sanitized.replace(val, token)

        for match in phone_pattern.finditer(sanitized):
            val = match.group(0)
            token = f"[PHONE_{idx+1}]"
            pii_map[token] = val
            pii_items_stripped.append(f"{token} stripped")
            sanitized = sanitized.replace(val, token)

        final_len = len(sanitized)
        if initial_len > 0:
            char_loss_ratio = (initial_len - final_len) / initial_len
            if char_loss_ratio > 0.50:
                logger.error(f"PII stripper removed {char_loss_ratio*100:.1f}% of text in doc {idx+1} — safety threshold exceeded")
            elif char_loss_ratio > 0.30:
                logger.warning(f"PII stripper removed {char_loss_ratio*100:.1f}% of text in doc {idx+1}")

        sanitized_texts.append(sanitized)

    logger.info(f"Node 1 PII Strip complete: {len(pii_items_stripped)} items stripped across {len(raw_texts)} documents.")

    return {
        "pii_map": pii_map,
        "sanitized_texts": sanitized_texts,
        "pii_items_stripped": pii_items_stripped,
    }


def safe_strip_pii(text: str, patient_demographics: dict = None) -> tuple[str, dict]:
    """
    Standalone safe PII stripping for a single text chunk.
    Returns (sanitized_text, pii_map).
    """
    demo = patient_demographics or {}
    res = node_01_pii_strip({
        "raw_texts": [text],
        "patient_demographics": demo
    })
    sanitized = res["sanitized_texts"][0] if res["sanitized_texts"] else text
    return sanitized, res["pii_map"]


