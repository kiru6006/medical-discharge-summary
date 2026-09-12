export interface Patient {
  id: number;
  mrn: string;
  name: string;
  age: number;
  gender: string;
  date_of_birth?: string | null;
  blood_group?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  referring_doctor?: string | null;
  referring_hospital?: string | null;
  insurance_provider?: string | null;
  insurance_policy_number?: string | null;
  created_at: string;
  updated_at: string;
  encounter_count?: number;
  last_visit_date?: string | null;
}

export interface PatientRegisterRequest {
  name: string;
  age: number;
  gender: string;
  date_of_birth?: string | null;
  blood_group?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  referring_doctor?: string | null;
  referring_hospital?: string | null;
  insurance_provider?: string | null;
  insurance_policy_number?: string | null;
  chief_complaint: string;
  encounter_type?: string;
  admitting_doctor?: string;
}

export interface PatientRegisterResponse {
  patient: Patient;
  encounter: Encounter;
}

export interface Encounter {
  id: number;
  patient_id: number;
  admission_date: string;
  discharge_date?: string | null;
  status: string; // active | discharged | summary_draft | summary_approved
  encounter_type: string; // inpatient | outpatient_consultation | follow_up
  primary_diagnosis?: string | null;
  secondary_diagnoses?: string[] | null;
  admitting_doctor?: string | null;
  department: string;
  notes?: string | null;
  created_at: string;
  updated_at: string;
  patient?: Patient;
  document_count?: number;
  medication_count?: number;
  summary_status?: string | null;
}

export interface DocumentItem {
  id: number;
  encounter_id: number;
  file_name: string;
  file_path: string;
  file_type: string;
  file_size_bytes: number;
  page_count?: number | null;
  document_type?: string | null;
  source_hospital?: string | null;
  source_hospital_name?: string | null;
  source_hospital_city?: string | null;
  source_hospital_type?: string | null;
  hospital_detection_method?: string | null;
  hospital_detection_confidence?: number | null;
  document_date?: string | null;
  is_external: boolean;
  ocr_confidence?: number | null;
  extraction_status: string; // pending | processing | completed | failed | low_quality
  extraction_method?: string | null;
  extracted_char_count?: number;
  extraction_warnings?: string[];
  extraction_error?: string | null;
  created_at: string;
  raw_text?: string | null;
  extracted_data_count?: number;
}

export interface ExtractedData {
  id: number;
  document_id: number;
  data_type: string;
  data: Record<string, any>;
  confidence: number;
  verified_by_doctor: boolean;
  verified_at?: string | null;
  original_text_snippet?: string | null;
  page_number?: number | null;
  extraction_warnings?: string[] | null;
  target_category?: string | null;
  acceptance_status: "pending" | "accepted" | "rejected" | "modified" | string;
  accepted_at?: string | null;
  accepted_by?: string | null;
  rejection_reason?: string | null;
  created_at: string;
}

export interface AcceptExtractionRequest {
  accepted_items: number[];
  rejected_items: number[];
  modified_items: Array<{
    id: number;
    data?: Record<string, any>;
    target_category?: string;
  }>;
}

export interface AcceptExtractionResponse {
  document_id: number;
  accepted_count: number;
  rejected_count: number;
  modified_count: number;
  pending_count: number;
  message: string;
}

export interface SetHospitalRequest {
  hospital_name: string;
  hospital_city?: string | null;
  hospital_type?: string | null;
  is_external?: boolean;
}

export interface CategoryCompletenessSource {
  hospital: string;
  is_external: boolean;
  document_count: number;
}

export interface CategoryCompletenessItem {
  name: string;
  title: string;
  priority: "critical" | "high" | "medium" | "standard" | string;
  format: string;
  status: "found" | "partial" | "missing" | string;
  sources: CategoryCompletenessSource[];
  data_point_count: number;
}

export interface CategoryCompletenessResponse {
  encounter_id: number;
  categories: CategoryCompletenessItem[];
  ready_to_generate: boolean;
}

export interface PatientHospitalItem {
  hospital_name: string;
  hospital_city?: string | null;
  hospital_type: string;
  is_external: boolean;
  document_count: number;
  date_range: {
    earliest?: string | null;
    latest?: string | null;
  };
}

export interface SystemConfig {
  environment: string;
  llm_provider: string;
  storage: string;
  home_hospital_name: string;
  home_hospital_city: string;
}

export interface DocumentDiagnostic {
  document_id: number;
  file_name: string;
  file_type: string;
  file_size_bytes: number;
  page_count: number;
  ocr_confidence: number;
  extraction_status: string;
  extraction_error?: string | null;
  extraction_method?: string | null;
  extracted_char_count: number;
  raw_text_length: number;
  raw_text_preview: string;
  structured_tables_count: number;
  pii_stripped_length: number;
  pii_strip_ratio: number;
  pii_items_stripped: string[];
  document_type_classified?: string | null;
  classification_confidence: number;
  extraction_prompt_used: string;
  extracted_data_count: number;
  extracted_data_types: Record<string, number>;
  extraction_warnings: string[];
  llm_input_text_length: number;
  llm_input_preview: string;
  llm_response_length: number;
  llm_model_used: string;
  processing_time_seconds: number;
}

export interface PipelineDocumentStatus {
  id: number;
  file_name: string;
  extraction_status: string;
  extraction_method?: string | null;
  extracted_char_count: number;
  data_points: number;
  warnings_count: number;
}

export interface PipelineStatus {
  encounter_id: number;
  documents: PipelineDocumentStatus[];
  total_extracted_data_points: number;
  summary_generation_possible: boolean;
  blockers: string[];
}

export interface LabResultItem {
  test_name: string;
  standardized_name: string;
  category: string;
  value?: string | null;
  value_numeric?: number | null;
  unit?: string | null;
  standardized_unit?: string | null;
  reference_range_text?: string | null;
  reference_low?: number | null;
  reference_high?: number | null;
  is_abnormal: boolean;
  abnormality_direction: "high" | "low" | "normal" | string;
  flag_as_printed?: string | null;
  clinical_significance: "critical" | "abnormal" | "normal" | string;
  confidence: number;
  source_document_id?: number | null;
  source_file_name?: string | null;
}

export interface LabSummary {
  encounter_id: number;
  categories: Record<string, LabResultItem[]>;
  trends: Record<string, any>;
  missing_expected_tests: string[];
  extraction_warnings_count: number;
  extraction_warnings: string[];
}

export interface ExaminationFindings {
  id?: number;
  encounter_id: number;
  bp_systolic?: number | null;
  bp_diastolic?: number | null;
  heart_rate?: number | null;
  spo2?: number | null;
  respiratory_rate?: number | null;
  temperature?: number | null;
  weight_kg?: number | null;
  height_cm?: number | null;
  bmi?: number | null;
  heart_sounds?: string | null;
  murmurs?: string | null;
  jvp?: string | null;
  pedal_edema?: string | null;
  breath_sounds?: string | null;
  added_sounds?: string | null;
  pallor: boolean;
  cyanosis: boolean;
  clubbing: boolean;
  lymphadenopathy: boolean;
  additional_findings?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface MedicalHistory {
  patient_mrn: string;
  comorbidities: string[];
  past_procedures: Array<{
    date?: string;
    procedure?: string;
    hospital?: string;
    details?: string;
  }>;
  baseline_medications: Medication[];
  external_documents_count: number;
}

export interface Medication {
  id: number;
  encounter_id: number;
  drug_name: string;
  generic_name?: string | null;
  dose: string;
  frequency: string;
  route: string;
  status: string; // continued | new | modified | stopped
  reason_for_change?: string | null;
  previous_dose?: string | null;
  source_document_id?: number | null;
  verified_by_doctor: boolean;
  created_at: string;
}

export interface FieldChange {
  field: string;
  from?: string | null;
  to?: string | null;
}

export interface MedicationChangeDetail {
  medication_id: number;
  drug_name: string;
  changes: FieldChange[];
}

export interface MedicationDiff {
  added: Medication[];
  removed: Medication[];
  modified: MedicationChangeDetail[];
  unchanged: Medication[];
}

export interface TimelineEvent {
  id: number;
  encounter_id: number;
  event_datetime: string;
  event_type: string;
  title: string;
  description?: string | null;
  severity?: string | null;
  source_document_id?: number | null;
  created_at: string;
}

export interface CriticalAlert {
  id: string;
  category: "lab_critical" | "lab_delta" | "verify_flag" | "guideline_gap" | string;
  label: string;
  value: string;
  severity: "critical" | "warning" | "info" | string;
  trend?: "up" | "down" | "neutral" | "warning" | string | null;
  section_key?: string | null;
}

export interface EvidenceLink {
  id: number;
  section_id: number;
  sentence_index: number;
  source_document_id?: number | null;
  page_number?: number | null;
  source_text: string;
  confidence: number;
}

export interface SummarySection {
  id: number;
  summary_id: number;
  section_key: string;
  section_title: string;
  content: string;
  sort_order: number;
  priority: "critical" | "high" | "medium" | "standard" | string;
  section_format: "text" | "table" | "structured_form" | string;
  is_edited: boolean;
  edited_at?: string | null;
  auto_promoted?: boolean;
  original_content?: string | null;
  flags?: string[] | null;
  evidence_links: EvidenceLink[];
}

export interface DischargeSummary {
  id: number;
  encounter_id: number;
  version: number;
  status: string; // draft | reviewed | approved
  summary_type: string; // discharge | consultation
  approved_by?: string | null;
  approved_at?: string | null;
  llm_model?: string | null;
  llm_provider?: string | null;
  generation_time_seconds?: number | null;
  flags_count: number;
  created_at: string;
  updated_at: string;
  sections: SummarySection[];
  critical_alerts?: CriticalAlert[];
}

export interface VerifyFlagResponse {
  section_key: string;
  remaining_flags: string[];
  priority: string;
  auto_promoted: boolean;
  summary_flags_count: number;
  content: string;
}

export interface AuditLog {
  id: number;
  created_at: string;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: number;
  description?: string | null;
  before_state?: any;
  after_state?: any;
  ip_address?: string | null;
  extra_metadata?: any;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

