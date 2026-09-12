from typing import Any
from agents.workflows.state import DischargeWorkflowState
from agents.prompts.constants import resolve_generic_name


def node_04_reconcile(state: DischargeWorkflowState) -> dict:
    """Node 4: Medication Reconciliation.
    Compares discharge medications against previous admission meds to classify:
    new, continued, modified, stopped.
    """
    extracted_data = state.get("extracted_data", [])
    prev_meds = state.get("previous_medications", [])

    extracted_meds: list[dict[str, Any]] = []
    for item in extracted_data:
        if item.get("data_type") == "medications":
            extracted_meds.append(item.get("data", {}))

    prev_map = {m.get("generic_name", m.get("drug_name", "")).lower().strip(): m for m in prev_meds}
    discharge_meds: list[dict[str, Any]] = []

    added: list[dict[str, Any]] = []
    modified: list[dict[str, Any]] = []
    continued: list[dict[str, Any]] = []

    for curr in extracted_meds:
        drug_name = curr.get("drug_name", "")
        generic_name = curr.get("generic_name") or resolve_generic_name(drug_name)
        key = generic_name.lower().strip()

        if key in prev_map:
            prev = prev_map[key]
            curr_dose = str(curr.get("dose", "")).strip().lower()
            prev_dose = str(prev.get("dose", "")).strip().lower()

            if curr_dose != prev_dose and prev_dose:
                curr["status"] = "modified"
                curr["previous_dose"] = prev.get("dose")
                modified.append(curr)
            else:
                curr["status"] = "continued"
                continued.append(curr)
        else:
            curr["status"] = "new"
            added.append(curr)

        discharge_meds.append(curr)

    # Detect stopped meds
    curr_keys = {m.get("generic_name", "").lower().strip() for m in discharge_meds}
    stopped = [p for k, p in prev_map.items() if k not in curr_keys]

    med_diff = {
        "added": added,
        "modified": modified,
        "continued": continued,
        "stopped": stopped,
    }

    return {
        "medication_diff": med_diff,
        "discharge_medications": discharge_meds,
    }
