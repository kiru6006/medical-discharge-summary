CLASSIFY_SYSTEM_PROMPT = """You are a medical document classifier for cardiology.
Given the text of a medical document, classify it into exactly ONE of these types:
- discharge_summary
- echo_report (echocardiogram)
- cath_report (cardiac catheterization / angiography)
- lab_report
- prescription
- progress_note (daily progress / clinical notes)
- operative_note (surgery / procedure report)
- referral_letter
- imaging_report (chest X-ray, CT, MRI)
- ecg_report (ECG interpretation text)

Respond with ONLY a JSON object:
{
  "document_type": "<type>",
  "confidence": 0.95,
  "reasoning": "<one sentence>"
}
"""
