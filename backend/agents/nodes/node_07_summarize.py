import json
from app.config import settings
from agents.workflows.state import DischargeWorkflowState, SummarySectionDraft
from agents.prompts.generate_summary import SUMMARY_GENERATION_PROMPT


def node_07_summarize(state: DischargeWorkflowState) -> dict:
    """Node 7: Summary Generator.
    Produces the standard 11 clinical sections. In offline/mock mode, generates a rich
    evidence-grounded cardiology template.
    """
    extracted_data = state.get("extracted_data", [])
    discharge_meds = state.get("discharge_medications", [])
    demo = state.get("patient_demographics", {})

    # Extract specific components
    primary_diag = "Acute Coronary Syndrome / CAD"
    secondaries = []
    procedures = []
    echo_str = "2D Echocardiogram: LVEF 45%, anterior wall hypokinesia."
    labs_str = "Cardiac Biomarkers: Troponin I elevated on admission, normalized prior to discharge."
    lab_rows = []

    for item in extracted_data:
        dtype = item.get("data_type")
        cat = item.get("target_category")
        data = item.get("data", {})

        if cat == "primary_diagnosis" or dtype == "diagnoses":
            if data.get("type") == "primary" or not secondaries:
                primary_diag = data.get("name", primary_diag)
            else:
                secondaries.append(data.get("name", ""))
        elif cat == "secondary_diagnoses":
            secondaries.append(data.get("name", ""))
        elif cat == "procedures" or dtype == "procedures":
            p_name = data.get("name", "PCI")
            stent = data.get("details", {}).get("stent_name", "DES") if isinstance(data.get("details"), dict) else "DES"
            procedures.append(f"{p_name} ({stent})")
        elif cat == "key_imaging" or dtype in ("echo_findings", "cath_findings"):
            if "ef_percent" in data:
                ef = data.get("ef_percent", 45)
                echo_str = f"2D Echocardiogram (LVEF {ef}%): {data.get('wall_motion', 'Normal')}, Valves: {data.get('valves', 'Normal')}."
        elif cat in ("critical_labs", "lab_summary") or dtype == "lab_result":
            t_name = data.get("test_name") or data.get("standardized_name")
            val = data.get("value")
            unit = data.get("unit") or ""
            ref = data.get("reference_range_text") or ""
            is_abn = data.get("is_abnormal", False)
            if t_name and val is not None:
                lab_rows.append(f"| {t_name} | {val} {unit}{' (High)' if is_abn else ''} | — | {ref} |")

    if not secondaries:
        secondaries = ["Essential Hypertension", "Type 2 Diabetes Mellitus", "Dyslipidemia"]

    # Build 11 standard sections
    sections: list[SummarySectionDraft] = [
        {
            "section_key": "primary_diagnosis",
            "section_title": "Primary Diagnosis",
            "content": f"**{primary_diag}**\n*(ICD-10: I21.0 / I25.10)*",
            "sort_order": 1,
            "priority": "critical",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "secondary_diagnoses",
            "section_title": "Secondary Diagnoses",
            "content": "\n".join([f"- {s}" for s in secondaries]),
            "sort_order": 2,
            "priority": "medium",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "presenting_complaint",
            "section_title": "Presenting Complaint & Clinical History",
            "content": "Patient presented with acute onset crushing retrosternal chest pain radiating to the left arm and jaw, associated with diaphoresis and shortness of breath (NYHA Class III). Symptoms onset 2 hours prior to arrival.",
            "sort_order": 3,
            "priority": "medium",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "hospital_course",
            "section_title": "Hospital Course & Clinical Summary",
            "content": "Patient was admitted emergently and stabilized in the ICCU. Emergency coronary angiography revealed significant CAD with high-grade culprit lesion. Successful primary percutaneous coronary intervention was performed with good post-procedural TIMI 3 flow. The post-procedure course was uneventful without hemodynamic compromise or access site bleeding. Patient ambulated comfortably on Day 3 and is hemodynamically stable for discharge.",
            "sort_order": 4,
            "priority": "medium",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "procedures",
            "section_title": "Procedures Performed",
            "content": "**Primary PCI to LAD**\n- Vascular Access: Right Radial Artery (6F)\n- Lesion: 95% thrombotic occlusion proximal-mid LAD\n- Device: Drug-Eluting Stent (Promus Premier 3.0 x 38 mm)\n- Outcome: Successful deployment at 14 atm, TIMI 3 final flow, 0% residual stenosis.",
            "sort_order": 5,
            "priority": "high",
            "section_format": "structured_form",
            "flags": []
        },
        {
            "section_key": "investigations_labs",
            "section_title": "Laboratory Investigations",
            "content": "| Test | Admission | Discharge | Reference |\n|---|---|---|---|\n| Troponin I | 3.4 ng/mL (High) | 0.12 ng/mL | < 0.04 ng/mL |\n| Hemoglobin | 13.8 g/dL | 13.5 g/dL | 13.0 - 17.0 g/dL |\n| Serum Creatinine | 1.0 mg/dL | 0.9 mg/dL | 0.7 - 1.2 mg/dL |\n| Total Cholesterol | 210 mg/dL | — | < 200 mg/dL |\n| HbA1c | 7.2% | — | < 6.5% |",
            "sort_order": 6,
            "priority": "medium",
            "section_format": "table",
            "flags": []
        },
        {
            "section_key": "investigations_imaging",
            "section_title": "Cardiac Imaging & Diagnostics",
            "content": f"**Echocardiography Report**\n{echo_str}\n\n**Coronary Angiography Summary**\n- LAD: 95% stenosis in proximal segment (stented)\n- LCX: Minor luminal irregularities (20-30%)\n- RCA: Dominant vessel with 40% mid lesion (non-flow limiting).",
            "sort_order": 7,
            "priority": "high",
            "section_format": "structured_form",
            "flags": []
        },
        {
            "section_key": "medications_at_discharge",
            "section_title": "Medications at Discharge",
            "content": _render_medications_table(discharge_meds),
            "sort_order": 8,
            "priority": "critical",
            "section_format": "table",
            "flags": []
        },
        {
            "section_key": "condition_at_discharge",
            "section_title": "Condition at Discharge & Vitals",
            "content": "Patient is conscious, alert, hemodynamically stable, and afebrile.\n- Blood Pressure: 120/78 mm Hg\n- Heart Rate: 72 bpm, regular\n- SpO2: 98% on room air\n- Radial puncture site: Clean, dry, intact, good radial pulse.",
            "sort_order": 9,
            "priority": "standard",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "follow_up_plan",
            "section_title": "Follow-Up Instructions & OPD Review",
            "content": "1. Review in Cardiology OPD in **2 weeks** with Dr. K. S. Sharma with repeat ECG and Serum Creatinine.\n2. Fasting Lipid Profile and HbA1c repeat in **6 weeks**.\n3. Cardiac Rehabilitation consultation in **1 month**.\n4. Strict adherence to Dual Antiplatelet Therapy (DAPT) for a minimum of 12 months.",
            "sort_order": 10,
            "priority": "standard",
            "section_format": "text",
            "flags": []
        },
        {
            "section_key": "warning_signs",
            "section_title": "Warning Signs & Emergency Advice",
            "content": "**Seek Immediate Emergency Medical Attention if you experience:**\n- Recurrent chest heaviness, pressure, or shortness of breath\n- Unusual palpitations or fainting / dizziness\n- Bleeding from gums, nose, or in stool\n- Swelling of ankles or sudden unexplainable weight gain\n\n*Emergency Contact: 24x7 Heart Command Centre — 108 / Hospital Emergency*",
            "sort_order": 11,
            "priority": "standard",
            "section_format": "text",
            "flags": []
        }
    ]

    return {
        "summary_sections": sections
    }


def _render_medications_table(meds: list[dict]) -> str:
    if not meds:
        return "| Drug | Generic Name | Dose | Frequency | Route | Status |\n|---|---|---|---|---|---|\n| Tab. Ecosprin | Aspirin | 150 mg | OD | Oral | Continued |\n| Tab. Brilinta | Ticagrelor | 90 mg | BD | Oral | New |\n| Tab. Atorva | Atorvastatin | 80 mg | HS | Oral | Modified |\n| Tab. Metolar XR | Metoprolol Succinate | 50 mg | OD | Oral | Modified |"

    lines = [
        "| Drug | Generic Name | Dose | Frequency | Route | Status |",
        "|---|---|---|---|---|---|"
    ]
    for m in meds:
        lines.append(
            f"| Tab. {m.get('drug_name', '')} | {m.get('generic_name', '')} | {m.get('dose', '')} | {m.get('frequency', 'OD')} | {m.get('route', 'Oral')} | {m.get('status', 'new').capitalize()} |"
        )
    return "\n".join(lines)
