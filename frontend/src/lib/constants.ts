export const API_BASE_URL = "/api/v1";

export const SECTION_KEYS = [
  "primary_diagnosis",
  "secondary_diagnoses",
  "presenting_complaint",
  "hospital_course",
  "procedures",
  "investigations_labs",
  "investigations_imaging",
  "medications_at_discharge",
  "condition_at_discharge",
  "follow_up_plan",
  "warning_signs",
  "patient_education",
] as const;

export const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  discharge_summary: "Discharge Summary",
  echo_report: "Echocardiography Report",
  cath_report: "Coronary Angiography / Cath Report",
  lab_report: "Laboratory Report",
  prescription: "Prescription",
  progress_note: "Clinical Progress Note",
  operative_note: "Operative / Surgical Note",
  referral_letter: "Referral Letter",
  imaging_report: "Imaging (X-Ray / CT / MRI)",
  ecg_report: "ECG Report",
};
