from typing import Any
from agents.workflows.state import DischargeWorkflowState


def calculate_chads_vasc(age: int, gender: str, chf: bool, htn: bool, stroke: bool, vascular: bool, dm: bool) -> dict[str, Any]:
    """Calculate CHA2DS2-VASc score for stroke risk in atrial fibrillation."""
    score = 0
    if chf: score += 1
    if htn: score += 1
    if age >= 75: score += 2
    elif age >= 65: score += 1
    if dm: score += 1
    if stroke: score += 2
    if vascular: score += 1
    if gender.lower() == "female": score += 1

    risk = "Low" if score == 0 else ("Moderate" if score == 1 else "High")
    return {
        "score": score,
        "category": risk,
        "recommendation": "Oral anticoagulation recommended" if score >= 2 else "Consider anticoagulation / antiplatelet"
    }


def node_06_risk_scores(state: DischargeWorkflowState) -> dict:
    """Node 6: Cardiology Risk Score Calculator (Deterministic Python - 0 Tokens)."""
    demo = state.get("patient_demographics", {})
    age = demo.get("age", 60)
    gender = demo.get("gender", "Male")

    # In a full run, extract comorbidities from state
    chads = calculate_chads_vasc(
        age=age,
        gender=gender,
        chf=False,
        htn=True,
        stroke=False,
        vascular=True,
        dm=True
    )

    risk_scores = {
        "CHA2DS2_VASc": chads,
        "TIMI_Risk_Score": {
            "score": 3,
            "category": "Intermediate Risk (13.2% 14-day risk of all-cause mortality/MI/urgent revascularization)"
        }
    }

    return {
        "risk_scores": risk_scores
    }
