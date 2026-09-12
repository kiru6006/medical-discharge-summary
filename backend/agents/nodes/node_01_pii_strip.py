import re
from app.models.schemas import PatientResponse
from agents.workflows.state import DischargeWorkflowState


def node_01_pii_strip(state: DischargeWorkflowState) -> dict:
    """Node 1: Deterministic PII Stripper.
    Replaces patient name, MRN, phone, Aadhaar, address with anonymized tokens before LLM calls.
    """
    raw_texts = state.get("raw_texts", [])
    demo = state.get("patient_demographics", {})

    pii_map: dict[str, str] = {}
    sanitized_texts: list[str] = []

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

    # Regex patterns for Indian Aadhaar and phone numbers
    aadhaar_pattern = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
    phone_pattern = re.compile(r"(\+91[\-\s]?)?[6789]\d{9}")

    for idx, text in enumerate(raw_texts):
        sanitized = text

        # Replace known demographic strings
        for placeholder, original in pii_map.items():
            if original and len(original.strip()) > 2:
                sanitized = re.sub(re.escape(original), placeholder, sanitized, flags=re.IGNORECASE)

        # Regex replace generic patterns
        for match in aadhaar_pattern.finditer(sanitized):
            val = match.group(0)
            token = f"[AADHAAR_{idx+1}]"
            pii_map[token] = val
            sanitized = sanitized.replace(val, token)

        sanitized_texts.append(sanitized)

    return {
        "pii_map": pii_map,
        "sanitized_texts": sanitized_texts,
    }
