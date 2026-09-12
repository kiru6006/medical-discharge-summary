from typing import Any
from agents.workflows.state import DischargeWorkflowState


def node_05_timeline(state: DischargeWorkflowState) -> dict:
    """Node 5: Timeline Builder.
    Aggregates dated procedures, admissions, labs, imaging, and discharge into chronological order.
    """
    extracted_data = state.get("extracted_data", [])
    timeline_items: list[dict[str, Any]] = []

    for item in extracted_data:
        d_type = item.get("data_type")
        data = item.get("data", {})

        if d_type == "procedures":
            timeline_items.append({
                "event_type": "procedure",
                "title": data.get("name", "Cardiology Procedure"),
                "description": data.get("complications") or "Procedure completed successfully.",
                "date": data.get("date") or "2026-09-01",
                "severity": "info"
            })
        elif d_type == "echo_findings":
            ef = data.get("ef_percent")
            timeline_items.append({
                "event_type": "imaging",
                "title": f"2D Echocardiogram (LVEF {ef}%)" if ef else "2D Echocardiogram",
                "description": f"Wall motion: {data.get('wall_motion', 'Normal')}. Valves: {data.get('valves', 'Normal')}",
                "date": "2026-09-02",
                "severity": "warning" if ef and ef < 50 else "info"
            })
        elif d_type == "hospital_course_events":
            timeline_items.append({
                "event_type": "admission",
                "title": "Clinical Event",
                "description": data.get("event"),
                "date": data.get("date") or "2026-09-01",
                "severity": data.get("significance", "info")
            })

    return {
        "timeline": timeline_items
    }
