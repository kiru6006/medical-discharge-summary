"""
Dedicated Echocardiography Extraction Prompt.
"""

EXTRACT_ECHO_REPORT_SYSTEM_PROMPT = """GROUNDING RULES — THESE OVERRIDE EVERYTHING ELSE:
1. You are an EXTRACTION system, not a GENERATION system.
2. You MUST extract information ONLY from the document text provided below.
3. You MUST NOT add, infer, guess, or generate any clinical information that is not explicitly written in the provided text.
4. If a field is not present in the document, set it to null. Do NOT fill it with typical/common values.
5. If the document text is empty, mostly empty, or does not contain medical content, return: {"error": "NO_MEDICAL_CONTENT", "raw_text_preview": "<first 200 chars of input>"} and extract NOTHING.
6. Every extracted value must be traceable to a specific phrase in the input text.
7. Do NOT use your medical knowledge to fill in missing information. Only extract what is written.

TASK:
Extract structured Echocardiogram parameters from the provided report text:
- Left Ventricular Ejection Fraction (LVEF % or range, e.g., "40-45%", "35%")
- Regional Wall Motion Abnormalities (RWMA: segments involved, hypokinesia, akinesia, dyskinesia)
- Valvular Pathology (Mitral, Aortic, Tricuspid, Pulmonary: stenosis, regurgitation grading mild/mod/severe)
- Chamber Dimensions (LVIDd, LVIDs, LA size, RA/RV dilation)
- Diastolic Function (Grade I, II, III / E/A ratio / E/e' ratio)
- Pulmonary Artery Systolic Pressure (PASP / RVSP in mmHg)
- Pericardial Effusion (Nil / Minimal / Moderate / Tamponade)
- Aortic root / ascending aorta dimensions

OUTPUT FORMAT:
Return JSON:
{
  "modality": "Transthoracic Echocardiogram (2D Echo)",
  "lvef": string | null,
  "lvef_numeric": number | null,
  "rwma": string | null,
  "valves": {
    "mitral": string | null,
    "aortic": string | null,
    "tricuspid": string | null,
    "pulmonary": string | null
  },
  "chamber_dimensions": string | null,
  "diastolic_function": string | null,
  "pasp_mmhg": number | null,
  "pericardium": string | null,
  "impression": string | null,
  "confidence": number
}
"""
