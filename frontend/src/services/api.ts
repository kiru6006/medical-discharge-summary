import {
  Patient,
  PatientRegisterRequest,
  PatientRegisterResponse,
  Encounter,
  DocumentItem,
  DocumentDiagnostic,
  PipelineStatus,
  LabSummary,
  ExaminationFindings,
  MedicalHistory,
  Medication,
  MedicationDiff,
  TimelineEvent,
  DischargeSummary,
  SummarySection,
  VerifyFlagResponse,
  AuditLog,
  PaginatedResponse,
  ExtractedData,
  AcceptExtractionRequest,
  AcceptExtractionResponse,
  SetHospitalRequest,
  CategoryCompletenessResponse,
  PatientHospitalItem,
  SystemConfig,
} from "../types";

const BASE_URL = "/api/v1";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${url}`, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(errorData.detail || `Request failed with status ${response.status}`);
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}

export const api = {
  // Patients
  getPatients: (search?: string, page = 1, pageSize = 20) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    if (search) params.append("search", search);
    return request<PaginatedResponse<Patient>>(`/patients?${params.toString()}`);
  },

  getPatient: (mrn: string) => request<Patient>(`/patients/${mrn}`),

  getPatientEncounters: (mrn: string, page = 1, pageSize = 20) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    return request<PaginatedResponse<Encounter>>(`/patients/${mrn}/encounters?${params.toString()}`);
  },

  getPatientMedicalHistory: (mrn: string) =>
    request<MedicalHistory>(`/patients/${mrn}/medical-history`),

  getMedicalHistory: (mrn: string) =>
    request<MedicalHistory>(`/patients/${mrn}/medical-history`),

  getExternalRecords: (mrn: string) =>
    request<DocumentItem[]>(`/patients/${mrn}/external-records`),

  getPatientTimeline: (mrn: string) =>
    request<TimelineEvent[]>(`/patients/${mrn}/timeline`),

  getPatientCurrentMeds: (mrn: string) =>
    request<Medication[]>(`/patients/${mrn}/medications/current`),

  registerPatient: (data: PatientRegisterRequest) =>
    request<PatientRegisterResponse>(`/patients/register`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // Encounters
  getEncounter: (id: number) => request<Encounter>(`/encounters/${id}`),

  createEncounter: (data: Partial<Encounter> & { patient_id: number; admission_date: string }) =>
    request<Encounter>(`/encounters`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  updateEncounter: (id: number, data: Partial<Encounter>) =>
    request<Encounter>(`/encounters/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  getEncounterDocuments: (id: number) => request<DocumentItem[]>(`/encounters/${id}/documents`),

  getEncounterMedications: (id: number, status?: string) => {
    const params = status ? `?status=${status}` : "";
    return request<Medication[]>(`/encounters/${id}/medications${params}`);
  },

  getEncounterTimeline: (id: number) =>
    request<TimelineEvent[]>(`/encounters/${id}/timeline`),

  getPipelineStatus: (encounterId: number) =>
    request<PipelineStatus>(`/encounters/${encounterId}/pipeline-status`),

  getLabSummary: (encounterId: number) =>
    request<LabSummary>(`/encounters/${encounterId}/lab-summary`),

  // Physical Examination Findings
  getExaminationFindings: (encounterId: number) =>
    request<ExaminationFindings | null>(`/encounters/${encounterId}/examination`),

  saveExaminationFindings: (encounterId: number, data: Partial<ExaminationFindings>) =>
    request<ExaminationFindings>(`/encounters/${encounterId}/examination`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // Documents
  uploadDocument: async (
    encounterId: number,
    file: File,
    documentType?: string,
    sourceHospital?: string,
    documentDate?: string,
    isExternal: boolean = false
  ) => {
    const formData = new FormData();
    formData.append("file", file);
    if (documentType) formData.append("document_type", documentType);
    if (sourceHospital) formData.append("source_hospital", sourceHospital);
    if (documentDate) formData.append("document_date", documentDate);
    formData.append("is_external", String(isExternal));

    const res = await fetch(`${BASE_URL}/encounters/${encounterId}/documents/upload`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || "Document upload failed");
    }
    return res.json() as Promise<DocumentItem>;
  },

  reExtractDocument: (id: number) =>
    request<DocumentItem>(`/documents/${id}/re-extract`, {
      method: "POST",
    }),

  getDocumentDiagnostic: (id: number) =>
    request<DocumentDiagnostic>(`/documents/${id}/diagnostic`),

  getDocumentText: (id: number) =>
    request<{ document_id: number; file_name: string; text: string; raw_text: string; extracted_char_count: number }>(
      `/documents/${id}/text`
    ),

  deleteDocument: (id: number) =>
    request<void>(`/documents/${id}`, { method: "DELETE" }),

  // Summaries
  generateSummary: (encounterId: number, documentIds: number[] = [], regenerate = false) =>
    request<{ summary_id: number; version: number; status: string; summary_type: string; sections: SummarySection[] }>(
      `/encounters/${encounterId}/summary/generate`,
      {
        method: "POST",
        body: JSON.stringify({ encounter_id: encounterId, document_ids: documentIds, regenerate }),
      }
    ),

  generateConsultationSummary: (encounterId: number, documentIds: number[] = [], regenerate = false) =>
    request<{ summary_id: number; version: number; status: string; summary_type: string; sections: SummarySection[] }>(
      `/encounters/${encounterId}/consultation-summary/generate`,
      {
        method: "POST",
        body: JSON.stringify({ encounter_id: encounterId, document_ids: documentIds, regenerate }),
      }
    ),

  getSummary: (id: number) => request<DischargeSummary>(`/summaries/${id}`),

  updateSummarySection: (summaryId: number, sectionKey: string, content: string) =>
    request<SummarySection>(`/summaries/${summaryId}/sections/${sectionKey}`, {
      method: "PATCH",
      body: JSON.stringify({ content }),
    }),

  verifySummaryFlag: (
    summaryId: number,
    sectionKey: string,
    flagText: string,
    resolutionNote?: string
  ) =>
    request<VerifyFlagResponse>(`/summaries/${summaryId}/sections/${sectionKey}/verify-flag`, {
      method: "POST",
      body: JSON.stringify({ flag_text: flagText, resolution_note: resolutionNote }),
    }),

  approveSummary: (summaryId: number, approvedBy = "Dr. K. S. Sharma") =>
    request<DischargeSummary>(`/summaries/${summaryId}/approve`, {
      method: "POST",
      body: JSON.stringify({ approved_by: approvedBy }),
    }),

  getSummaryPdfUrl: (summaryId: number) => `${BASE_URL}/summaries/${summaryId}/export/pdf`,

  // Medications
  updateMedication: (id: number, data: Partial<Medication>) =>
    request<Medication>(`/medications/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  compareMedications: (mrn: string, currentEncounterId: number, prevEncounterId: number) =>
    request<MedicationDiff>(
      `/patients/${mrn}/medications/diff?encounter_current=${currentEncounterId}&encounter_previous=${prevEncounterId}`
    ),

  // Documents Extracted Data & Hospital Mapping (v2.5)
  getDocumentExtractedData: (id: number) =>
    request<ExtractedData[]>(`/documents/${id}/extracted-data`),

  acceptExtraction: (id: number, req: AcceptExtractionRequest) =>
    request<AcceptExtractionResponse>(`/documents/${id}/accept-extraction`, {
      method: "POST",
      body: JSON.stringify(req),
    }),

  setDocumentHospital: (id: number, req: SetHospitalRequest) =>
    request<DocumentItem>(`/documents/${id}/set-hospital`, {
      method: "POST",
      body: JSON.stringify(req),
    }),

  getCategoryCompleteness: (encounterId: number) =>
    request<CategoryCompletenessResponse>(`/encounters/${encounterId}/category-completeness`),

  getPatientHospitals: (mrn: string) =>
    request<PatientHospitalItem[]>(`/patients/${mrn}/hospitals`),

  getSystemConfig: () =>
    request<SystemConfig>(`/system/config`),

  updateSystemConfig: (req: Partial<SystemConfig>) =>
    request<SystemConfig>(`/system/config`, {
      method: "PATCH",
      body: JSON.stringify(req),
    }),

  // Audit
  getAuditLogs: (page = 1, pageSize = 50) =>
    request<PaginatedResponse<AuditLog>>(`/audit-logs?page=${page}&page_size=${pageSize}`),

  getAuditSummary: () => request<any>(`/audit-logs/summary`),
};


