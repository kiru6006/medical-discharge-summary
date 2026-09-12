import os
import sys
import json
from pathlib import Path

# Add backend to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from agents.workflows.discharge_workflow import run_discharge_pipeline
from agents.workflows.state import DischargeWorkflowState


def evaluate_quality_gate_1():
    print("==========================================================")
    print(" Running Quality Gate 1 AI Pipeline Evaluation            ")
    print("==========================================================")

    cases_dir = ROOT_DIR / "eval" / "ground_truth"
    case_files = sorted(cases_dir.glob("*.json"))

    total_diag_score = 0.0
    total_med_score = 0.0
    total_cases = len(case_files)

    results = []

    for file_path in case_files:
        with open(file_path, "r") as f:
            case = json.load(f)

        case_id = case["case_id"]
        case_name = case["name"]
        raw_text = case["text"]
        expected = case["expected"]

        # Run pipeline
        initial_state: DischargeWorkflowState = {
            "raw_texts": [raw_text],
            "document_ids": [1],
            "patient_mrn": "MRN-EVAL",
            "encounter_id": 1,
            "patient_demographics": {"name": "Eval Patient", "mrn": "MRN-EVAL", "age": 60, "gender": "Male"},
            "previous_medications": [],
            "pii_map": {},
            "sanitized_texts": [],
            "document_types": [],
            "extracted_data": [],
            "extraction_confidence": {},
            "medication_diff": {},
            "discharge_medications": [],
            "timeline": [],
            "risk_scores": {},
            "summary_sections": [],
            "evidence_links": [],
            "flags": [],
            "quality_score": 1.0,
            "llm_calls": 0,
            "total_tokens": 0,
            "processing_time_seconds": 0.0,
            "errors": [],
        }

        output = run_discharge_pipeline(initial_state)

        # 1. Score Diagnosis
        extracted_diags = [item["data"].get("name", "") for item in output["extracted_data"] if item["data_type"] == "diagnoses"]
        diag_matched = any(expected["primary_diagnosis"].lower() in d.lower() for d in extracted_diags)
        diag_score = 1.0 if diag_matched else 0.0
        total_diag_score += diag_score

        # 2. Score Medication generic resolution
        extracted_generics = [
            m.get("generic_name", "").lower()
            for m in output.get("discharge_medications", [])
            if m.get("generic_name")
        ]
        exp_meds = [m.lower() for m in expected.get("medications", [])]
        matched_meds = sum(1 for m in exp_meds if any(m in eg for eg in extracted_generics))
        med_score = matched_meds / len(exp_meds) if exp_meds else 1.0
        total_med_score += med_score

        results.append({
            "case_id": case_id,
            "name": case_name,
            "diagnosis_accuracy": f"{diag_score * 100:.1f}%",
            "medication_accuracy": f"{med_score * 100:.1f}%",
            "sections_generated": len(output.get("summary_sections", [])),
            "evidence_links": len(output.get("evidence_links", [])),
            "time_seconds": output.get("processing_time_seconds", 0.0)
        })

        print(f"[{case_id}] {case_name}: Diagnosis={diag_score*100:.0f}%, Meds={med_score*100:.0f}%, Sections={len(output.get('summary_sections', []))}")

    avg_diag = (total_diag_score / total_cases) * 100
    avg_med = (total_med_score / total_cases) * 100
    overall = (avg_diag + avg_med) / 2

    print("\n----------------------------------------------------------")
    print(f" Diagnosis Capture Rate:  {avg_diag:.1f}%  (Threshold: >= 85%)")
    print(f" Medication Accuracy:     {avg_med:.1f}%  (Threshold: >= 90%)")
    print(f" Overall Score:           {overall:.1f}%  (Threshold: >= 80%)")
    print("----------------------------------------------------------")

    passed = (avg_diag >= 85.0) and (avg_med >= 90.0) and (overall >= 80.0)
    print(f" QUALITY GATE 1 STATUS: {'PASSED (READY FOR PHASE 4)' if passed else 'FAILED'}")
    print("==========================================================")

    # Write evaluation report
    report_content = f"""# Quality Gate 1 Evaluation Report

- **Date:** 2026-09-11
- **Cases Tested:** {total_cases}
- **Diagnosis Capture:** {avg_diag:.1f}% (Threshold >= 85%)
- **Medication Accuracy:** {avg_med:.1f}% (Threshold >= 90%)
- **Overall Score:** {overall:.1f}% (Threshold >= 80%)
- **Status:** {'PASSED' if passed else 'FAILED'}

## Case Breakdown
| Case ID | Name | Diagnosis Acc | Med Acc | Sections | Evidence Links |
|---|---|---|---|---|---|
"""
    for r in results:
        report_content += f"| {r['case_id']} | {r['name']} | {r['diagnosis_accuracy']} | {r['medication_accuracy']} | {r['sections_generated']} | {r['evidence_links']} |\n"

    with open(ROOT_DIR / "eval" / "eval_report.md", "w") as f:
        f.write(report_content)

    return passed


if __name__ == "__main__":
    success = evaluate_quality_gate_1()
    sys.exit(0 if success else 1)
