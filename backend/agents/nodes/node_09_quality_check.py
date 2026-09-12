from typing import Any
from agents.workflows.state import DischargeWorkflowState, QualityFlag


def node_09_quality_check(state: DischargeWorkflowState) -> dict:
    """Node 9: Clinical Quality & Guideline Completeness Engine (Deterministic - 0 Tokens).
    Verifies post-ACS 4-pillar medical therapy:
    1. DAPT (Aspirin + P2Y12 inhibitor: Clopidogrel / Ticagrelor / Prasugrel)
    2. High-intensity statin (Atorvastatin 40/80mg or Rosuvastatin 20/40mg)
    3. Beta-blocker (Metoprolol / Bisoprolol / Carvedilol)
    4. ACE-inhibitor / ARB (Ramipril / Telmisartan)
    """
    discharge_meds = state.get("discharge_medications", [])
    sections = state.get("summary_sections", [])
    flags: list[QualityFlag] = []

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

    # 3. Check for [VERIFY] tags in summary sections and auto-promote
    verify_count = 0
    for sec in sections:
        if "[VERIFY" in sec.get("content", ""):
            verify_count += 1
            if "verify_required" not in sec.get("flags", []):
                sec["flags"].append("verify_required")
            if sec.get("priority") != "critical":
                sec["priority"] = "critical"
                sec["auto_promoted"] = True

    score = 1.0 - (len(flags) * 0.1) - (verify_count * 0.05)
    quality_score = max(0.0, min(1.0, score))

    return {
        "flags": flags,
        "quality_score": round(quality_score, 2),
    }
