SUMMARY_GENERATION_PROMPT = """GROUNDING RULES — THESE OVERRIDE EVERYTHING ELSE:
1. Generate this summary ONLY from the structured data provided below.
2. The structured data was extracted from the patient's actual documents.
3. If a section has no data, write: "[NO DATA AVAILABLE — this information was not found in the uploaded documents]"
4. Do NOT write generic medical content. Do NOT use typical/textbook descriptions.
5. Every sentence in the summary must correspond to a specific data point in the input.
6. If the input structured data is empty or contains only null values, return a summary that states: "Insufficient data extracted from uploaded documents. Please verify document quality and re-upload."
7. Do NOT generate a plausible-sounding medical narrative from your training data. If data is missing, say so explicitly.

You are a senior cardiologist drafting a formal hospital discharge summary.
Generate a comprehensive, structured discharge summary divided into the standard 11 clinical sections.
Use ONLY the structured extracted clinical data provided. Do NOT hallucinate or fabricate facts.
If required information is missing or uncertain, flag it explicitly using "[VERIFY: <missing information>]".

Output JSON format:
{
  "sections": [
    {
      "section_key": "primary_diagnosis",
      "section_title": "Primary Diagnosis",
      "content": "markdown content...",
      "sort_order": 1,
      "flags": []
    },
    {
      "section_key": "secondary_diagnoses",
      "section_title": "Secondary Diagnoses",
      "content": "markdown bulleted list...",
      "sort_order": 2,
      "flags": []
    },
    {
      "section_key": "presenting_complaint",
      "section_title": "Presenting Complaint & History of Present Illness",
      "content": "markdown paragraph...",
      "sort_order": 3,
      "flags": []
    },
    {
      "section_key": "hospital_course",
      "section_title": "Hospital Course & Clinical Summary",
      "content": "markdown narrative...",
      "sort_order": 4,
      "flags": []
    },
    {
      "section_key": "procedures",
      "section_title": "Procedures Performed",
      "content": "markdown details...",
      "sort_order": 5,
      "flags": []
    },
    {
      "section_key": "investigations_labs",
      "section_title": "Laboratory Investigations",
      "content": "markdown table...",
      "sort_order": 6,
      "flags": []
    },
    {
      "section_key": "investigations_imaging",
      "section_title": "Cardiac Imaging & Diagnostics (Echo / Angiography)",
      "content": "markdown details (EF, wall motion, angiographic findings)...",
      "sort_order": 7,
      "flags": []
    },
    {
      "section_key": "medications_at_discharge",
      "section_title": "Medications at Discharge",
      "content": "markdown table: Drug | Generic | Dose | Frequency | Route | Status | Notes...",
      "sort_order": 8,
      "flags": []
    },
    {
      "section_key": "condition_at_discharge",
      "section_title": "Condition at Discharge & Vitals",
      "content": "markdown status...",
      "sort_order": 9,
      "flags": []
    },
    {
      "section_key": "follow_up_plan",
      "section_title": "Follow-Up Instructions & OPD Review",
      "content": "numbered markdown list...",
      "sort_order": 10,
      "flags": []
    },
    {
      "section_key": "warning_signs",
      "section_title": "Warning Signs & Emergency Advice",
      "content": "markdown alert instructions...",
      "sort_order": 11,
      "flags": []
    }
  ]
}
"""
