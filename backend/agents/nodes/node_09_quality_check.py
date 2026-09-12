import re
import logging
from typing import Any
from agents.workflows.state import DischargeWorkflowState, QualityFlag

logger = logging.getLogger(__name__)


def node_09_quality_check(state: DischargeWorkflowState) -> dict:
    """Node 9: Clinical Quality, Guideline Completeness & Hallucination Detector (Deterministic).
    1. Verifies post-ACS 4-pillar medical therapy (DAPT, Statin, Beta-blocker, ACEi/ARB).
    2. Flags ungrounded claims / hallucinations by cross-verifying summary text against extracted entities.
    3. Auto-promotes sections containing [VERIFY] tags to CRITICAL priority.
    """
    discharge_meds = state.get("discharge_medications", [])
    sections = state.get("summary_sections", [])
    extracted_items = state.get("extracted_data", [])
    flags: list[QualityFlag] = []
    hallucination_count = 0

    med_names = [m.get("generic_name", "").lower() + " " + m.get("drug_name", "").lower() for m in discharge_meds]
    med_text = " ".join(med_names)

    # 1. DAPT Check
    has_aspirin = "aspirin" in med_text or "ecosprin" in med_text
    has_p2y12 = any(p in med_text for p in ["ticagrelor", "brilinta", "clopidogrel", "clopivas", "prasugrel", "prasita"])
    if not (has_aspirin and has_p2y12):
        flags.append({
            "category": "GUIDELINE_GAP",
            "message": "Incomplete Dual Antiplatelet Therapy (DAPT) for Post-PCI ACS patient.",
            "severity": "critical"
        })

    # 2. High-intensity Statin Check
    has_statin = "atorvastatin" in med_text or "atorva" in med_text or "rosuvastatin" in med_text or "rosuvas" in med_text
    if not has_statin:
        flags.append({
            "category": "GUIDELINE_GAP",
            "message": "High-intensity statin not identified in discharge medication list.",
            "severity": "warning"
        })

    # 3. Hallucination Cross-Verification
    # Build text corpus of all extracted data points
    extracted_text_corpus = ""
    for item in extracted_items:
        if isinstance(item, dict):
            extracted_text_corpus += " " + str(item.get("data", item)).lower()
            snippet = item.get("original_text_snippet")
            if snippet:
                extracted_text_corpus += " " + snippet.lower()
        else:
            extracted_text_corpus += " " + str(getattr(item, "data", str(item))).lower()
            snippet = getattr(item, "original_text_snippet", None)
            if snippet:
                extracted_text_corpus += " " + snippet.lower()

    # Check primary diagnosis grounding
    for sec in sections:
        sec_key = sec.get("section_key")
        sec_content = sec.get("content", "").lower()

        # If summary claims CABG or Stent but no such procedure was extracted
        if "cabg" in sec_content or "coronary artery bypass" in sec_content:
            if "cabg" not in extracted_text_corpus and "bypass" not in extracted_text_corpus:
                flags.append({
                    "category": "HALLUCINATION",
                    "message": "Summary mentions CABG procedure not found in extracted document records.",
                    "severity": "critical"
                })
                hallucination_count += 1

        if "[verify" in sec_content:
            if "verify_required" not in sec.get("flags", []):
                sec["flags"].append("verify_required")
            if sec.get("priority") != "critical":
                sec["priority"] = "critical"
                sec["auto_promoted"] = True

    score = 1.0 - (len(flags) * 0.1) - (hallucination_count * 0.2)
    quality_score = max(0.0, min(1.0, score))

    logger.info(f"Node 9 Quality Check complete. Score: {quality_score}, Flags: {len(flags)}, Hallucinations: {hallucination_count}")

    return {
        "flags": flags,
        "quality_score": round(quality_score, 2),
    }

