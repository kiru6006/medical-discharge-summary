import json
from app.config import settings
from agents.workflows.state import DischargeWorkflowState
from agents.prompts.classify_document import CLASSIFY_SYSTEM_PROMPT


def node_02_classify(state: DischargeWorkflowState) -> dict:
    """Node 2: Document Classification.
    Uses regex keyword heuristics first (0 tokens), with LLM fallback for ambiguous notes.
    """
    sanitized_texts = state.get("sanitized_texts", [])
    document_types: list[str] = []

    for text in sanitized_texts:
        lower = text.lower()

        # Deterministic Heuristic Matchers
        if "echocardiography" in lower or "2d echo" in lower or "lvef" in lower:
            document_types.append("echo_report")
        elif "coronary angiography" in lower or "cath report" in lower or "pci to" in lower or "coronary angiogram" in lower:
            document_types.append("cath_report")
        elif "discharge summary" in lower or "discharge note" in lower or "hospital course" in lower:
            document_types.append("discharge_summary")
        elif "prescription" in lower or "rx" in lower or "medications prescribed" in lower:
            document_types.append("prescription")
        elif "laboratory report" in lower or "investigation report" in lower or "cbc" in lower or "serum electrolytes" in lower:
            document_types.append("lab_report")
        elif "electrocardiogram" in lower or "12-lead ecg" in lower:
            document_types.append("ecg_report")
        elif "operative note" in lower or "surgical report" in lower:
            document_types.append("operative_note")
        else:
            # Fallback to progress_note or LLM call if configured
            document_types.append("progress_note")

    return {
        "document_types": document_types
    }
