from agents.workflows.state import DischargeWorkflowState


def node_10_pii_reinsert(state: DischargeWorkflowState) -> dict:
    """Node 10: Deterministic PII Re-inserter.
    Restores real patient demographics back into generated summary sections using the stored pii_map.
    """
    sections = state.get("summary_sections", [])
    pii_map = state.get("pii_map", {})

    reinserted_sections = []
    for sec in sections:
        content = sec["content"]
        for placeholder, original in pii_map.items():
            if placeholder in content:
                content = content.replace(placeholder, original)

        reinserted_sections.append({
            "section_key": sec["section_key"],
            "section_title": sec["section_title"],
            "content": content,
            "sort_order": sec["sort_order"],
            "flags": sec["flags"]
        })

    return {
        "summary_sections": reinserted_sections
    }
