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
  ClinicalMetadataResponse,
  ClinicalDocumentItem,
  DocumentPageItem,
  ClinicalFactItem,
  CategorySummaryTile,
  DailyRecordGroup,
  PhysicianReviewCreate,
  PhysicianReviewItem,
  ClinicalReportSummaryItem,
  ExportReportResponse,
  SummaryVerificationOverview,
  SummaryClaimItem,
  VerificationExperimentItem,
  DemoClinicianAccount,
  ClinicianProfile,
  PhysicianDashboardData,
  DirectoryPatientItem,
  DuplicateCandidate,
  WorkspaceRegisterPayload,
  Patient360Overview,
  Patient360CategoryItem,
  PatientSearchHit,
  ClinicalNoteItem,
  LongitudinalRecordResponse,
  CareTeamMember,
} from "../types";
import {
  isStaticHostingDemo,
  handleStaticDemoRequest,
  handleStaticDemoUpload,
} from "./staticDemoAdapter";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export function getAuthToken(): string | null {
  try {
    return localStorage.getItem("cardio_auth_token");
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null): void {
  try {
    if (token) localStorage.setItem("cardio_auth_token", token);
    else localStorage.removeItem("cardio_auth_token");
    window.dispatchEvent(new Event("cardio-auth-changed"));
  } catch {
    // ignore storage errors
  }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  if (isStaticHostingDemo()) {
    return handleStaticDemoRequest<T>(url, options);
  }

  const token = getAuthToken();
  const authHeader: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${url}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...authHeader,
        ...(options?.headers as Record<string, string>),
      },
    });
  } catch (netErr) {
    // If running on a static preview without a running backend, activate labeled synthetic demo fallback
    if (!import.meta.env.VITE_API_BASE_URL) {
      localStorage.setItem("cardio_force_static_demo", "true");
      window.dispatchEvent(new Event("cardio-auth-changed"));
      return handleStaticDemoRequest<T>(url, options);
    }
    throw netErr;
  }

  // Static hosting (e.g. GitHub Pages) returns 405 Method Not Allowed on POST /api/v1/* when no backend exists
  if (response.status === 405 && !import.meta.env.VITE_API_BASE_URL) {
    localStorage.setItem("cardio_force_static_demo", "true");
    window.dispatchEvent(new Event("cardio-auth-changed"));
    return handleStaticDemoRequest<T>(url, options);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: response.statusText }));
    const detail =
      typeof errorData.detail === "string"
        ? errorData.detail
        : errorData.detail?.message || JSON.stringify(errorData.detail || response.statusText);
    const errObj = new Error(detail || `Request failed with status ${response.status}`) as Error & {
      status?: number;
      detailData?: unknown;
    };
    errObj.status = response.status;
    errObj.detailData = errorData.detail;
    throw errObj;
  }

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
    if (isStaticHostingDemo()) {
      return (await handleStaticDemoUpload(encounterId, file, {
        document_type: documentType,
        source_hospital: sourceHospital,
        document_date: documentDate,
        is_external: isExternal,
      })) as DocumentItem;
    }

    const formData = new FormData();
    formData.append("file", file);
    if (documentType) formData.append("document_type", documentType);
    if (sourceHospital) formData.append("source_hospital", sourceHospital);
    if (documentDate) formData.append("document_date", documentDate);
    formData.append("is_external", String(isExternal));

    const token = getAuthToken();
    let res: Response;
    try {
      res = await fetch(`${BASE_URL}/encounters/${encounterId}/documents/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: formData,
      });
    } catch (netErr) {
      if (!import.meta.env.VITE_API_BASE_URL) {
        localStorage.setItem("cardio_force_static_demo", "true");
        window.dispatchEvent(new Event("cardio-auth-changed"));
        return (await handleStaticDemoUpload(encounterId, file, {
          document_type: documentType,
          source_hospital: sourceHospital,
          document_date: documentDate,
          is_external: isExternal,
        })) as DocumentItem;
      }
      throw netErr;
    }

    if (res.status === 405 && !import.meta.env.VITE_API_BASE_URL) {
      localStorage.setItem("cardio_force_static_demo", "true");
      window.dispatchEvent(new Event("cardio-auth-changed"));
      return (await handleStaticDemoUpload(encounterId, file, {
        document_type: documentType,
        source_hospital: sourceHospital,
        document_date: documentDate,
        is_external: isExternal,
      })) as DocumentItem;
    }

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

  getAuditSummary: () => request<Record<string, unknown>>(`/audit-logs/summary`),

  // Clinical Document Intelligence (v3.1)
  getClinicalMetadata: () => request<ClinicalMetadataResponse>(`/clinical-config/metadata`),

  uploadClinicalDocument: async (
    encounterId: number,
    file: File,
    opts?: {
      document_type?: string;
      clinical_department?: string;
      author_name?: string;
      professional_role?: string;
      document_date?: string;
      clinical_event_date?: string;
    }
  ): Promise<ClinicalDocumentItem> => {
    const fd = new FormData();
    fd.append("file", file);
    if (opts?.document_type) fd.append("document_type", opts.document_type);
    if (opts?.clinical_department) fd.append("clinical_department", opts.clinical_department);
    if (opts?.author_name) fd.append("author_name", opts.author_name);
    if (opts?.professional_role) fd.append("professional_role", opts.professional_role);
    if (opts?.document_date) fd.append("document_date", opts.document_date);
    if (opts?.clinical_event_date) fd.append("clinical_event_date", opts.clinical_event_date);

    if (isStaticHostingDemo()) {
      return (await handleStaticDemoUpload(encounterId, file, opts)) as ClinicalDocumentItem;
    }

    const token = getAuthToken();
    let res: Response;
    try {
      res = await fetch(`${BASE_URL}/encounters/${encounterId}/clinical-documents/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: fd,
      });
    } catch (netErr) {
      if (!import.meta.env.VITE_API_BASE_URL) {
        localStorage.setItem("cardio_force_static_demo", "true");
        window.dispatchEvent(new Event("cardio-auth-changed"));
        return (await handleStaticDemoUpload(encounterId, file, opts)) as ClinicalDocumentItem;
      }
      throw netErr;
    }
    if (res.status === 405 && !import.meta.env.VITE_API_BASE_URL) {
      localStorage.setItem("cardio_force_static_demo", "true");
      window.dispatchEvent(new Event("cardio-auth-changed"));
      return (await handleStaticDemoUpload(encounterId, file, opts)) as ClinicalDocumentItem;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Upload failed (${res.status})`);
    }
    return res.json();
  },

  getClinicalDocuments: (encounterId: number) =>
    request<ClinicalDocumentItem[]>(`/encounters/${encounterId}/clinical-documents`),

  getClinicalDocumentPages: (docId: number) =>
    request<DocumentPageItem[]>(`/clinical-documents/${docId}/pages`),

  getClinicalDocumentFileUrl: (docId: number) => `${BASE_URL}/clinical-documents/${docId}/file`,

  retryClinicalDocumentStage: (docId: number, stage: string) =>
    request<ClinicalDocumentItem>(`/clinical-documents/${docId}/retry-stage`, {
      method: "POST",
      body: JSON.stringify({ stage }),
    }),

  resolveQuarantine: (docId: number, action: "CONFIRM_ASSIGN" | "REJECT_DELETE", reason: string, reviewerName = "Dr. K. S. Sharma") =>
    request<ClinicalDocumentItem>(`/clinical-documents/${docId}/resolve-quarantine`, {
      method: "POST",
      body: JSON.stringify({ action, reason, reviewer_name: reviewerName }),
    }),

  getClinicalCategories: (encounterId: number) =>
    request<CategorySummaryTile[]>(`/encounters/${encounterId}/clinical-categories`),

  getClinicalFacts: (
    encounterId: number,
    filters?: {
      category?: string;
      role?: string;
      department?: string;
      review_status?: string;
      only_conflicts?: boolean;
      only_uncertain?: boolean;
    }
  ) => {
    const params = new URLSearchParams();
    if (filters?.category) params.append("category", filters.category);
    if (filters?.role) params.append("role", filters.role);
    if (filters?.department) params.append("department", filters.department);
    if (filters?.review_status) params.append("review_status", filters.review_status);
    if (filters?.only_conflicts) params.append("only_conflicts", "true");
    if (filters?.only_uncertain) params.append("only_uncertain", "true");
    const qs = params.toString() ? `?${params.toString()}` : "";
    return request<ClinicalFactItem[]>(`/encounters/${encounterId}/clinical-facts${qs}`);
  },

  getDailyClinicalRecords: (
    encounterId: number,
    filters?: { role?: string; department?: string; category?: string; review_status?: string }
  ) => {
    const params = new URLSearchParams();
    if (filters?.role) params.append("role", filters.role);
    if (filters?.department) params.append("department", filters.department);
    if (filters?.category) params.append("category", filters.category);
    if (filters?.review_status) params.append("review_status", filters.review_status);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return request<DailyRecordGroup[]>(`/encounters/${encounterId}/daily-records${qs}`);
  },

  generateClinicalSummary: (
    encounterId: number,
    summaryScope: "document" | "category" | "daily" | "encounter" | "longitudinal" | "discharge_draft",
    scopeKey = "all",
    documentId?: number
  ) =>
    request<ClinicalReportSummaryItem>(`/encounters/${encounterId}/clinical-summaries/generate`, {
      method: "POST",
      body: JSON.stringify({ summary_scope: summaryScope, scope_key: scopeKey, document_id: documentId }),
    }),

  getClinicalSummaries: (encounterId: number) =>
    request<ClinicalReportSummaryItem[]>(`/encounters/${encounterId}/clinical-summaries`),

  submitPhysicianReview: (req: PhysicianReviewCreate) =>
    request<PhysicianReviewItem>(`/reviews`, {
      method: "POST",
      body: JSON.stringify(req),
    }),

  bulkReviewFacts: (encounterId: number, factIds: number[], reviewerName = "Dr. K. S. Sharma") =>
    request<{ accepted_ids: number[]; blocked_high_risk_ids: number[]; message: string }>(`/reviews/bulk`, {
      method: "POST",
      body: JSON.stringify({ encounter_id: encounterId, fact_ids: factIds, reviewer_name: reviewerName, decision: "ACCEPT" }),
    }),

  getEncounterReviews: (encounterId: number) =>
    request<PhysicianReviewItem[]>(`/encounters/${encounterId}/reviews`),

  exportClinicalReport: (encounterId: number, reportType = "complete_encounter") =>
    request<ExportReportResponse>(`/encounters/${encounterId}/reports/export?report_type=${encodeURIComponent(reportType)}`),

  // Factuality Verification & Research (v3.0/v3.1)
  verifySummary: (summaryId: number) =>
    request<SummaryVerificationOverview>(`/summaries/${summaryId}/verify`, { method: "POST" }),

  getSummaryVerification: (summaryId: number) =>
    request<SummaryVerificationOverview>(`/summaries/${summaryId}/verification`),

  getSummaryClaims: (summaryId: number) =>
    request<SummaryClaimItem[]>(`/summaries/${summaryId}/claims`),

  reviewSummaryClaim: (
    claimId: number,
    payload: {
      doctor_review_status: string;
      doctor_notes?: string;
      override_status?: string;
      override_error_type?: string;
    }
  ) =>
    request<SummaryClaimItem>(`/claims/${claimId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listExperiments: () => request<VerificationExperimentItem[]>(`/experiments`),

  createExperiment: (payload: {
    name: string;
    description?: string;
    dataset_version: string;
    dataset_split?: string;
    generator_model: string;
    generator_version: string;
    verifier_model: string;
    verifier_version: string;
    prompt_version: string;
  }) =>
    request<VerificationExperimentItem>(`/experiments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // HIS Clinician Auth, Dashboard, IPD/OPD & Patient 360° (v3.2)
  getDemoAccounts: () => request<DemoClinicianAccount[]>(`/auth/demo-accounts`),

  loginClinician: async (username: string, demoPin = "demo123") => {
    const res = await request<{ access_token: string; clinician: ClinicianProfile }>(`/auth/login`, {
      method: "POST",
      body: JSON.stringify({ username, demo_pin: demoPin }),
    });
    setAuthToken(res.access_token);
    return res;
  },

  logoutClinician: () => {
    setAuthToken(null);
  },

  getCurrentPhysician: () => request<ClinicianProfile>(`/physicians/me`),

  getPhysicianDashboard: () => request<PhysicianDashboardData>(`/physicians/me/dashboard`),

  getPhysicianDirectoryPatients: (opts?: {
    search?: string;
    scope?: string;
    department?: string;
    data_source?: string;
    has_documents?: boolean;
    page?: number;
    pageSize?: number;
  }) => {
    const params = new URLSearchParams({
      page: String(opts?.page || 1),
      page_size: String(opts?.pageSize || 20),
    });
    if (opts?.search) params.append("search", opts.search);
    if (opts?.scope) params.append("scope", opts.scope);
    if (opts?.department) params.append("department", opts.department);
    if (opts?.data_source) params.append("data_source", opts.data_source);
    if (opts?.has_documents !== undefined) params.append("has_documents", String(opts.has_documents));
    return request<PaginatedResponse<DirectoryPatientItem>>(`/physicians/me/patients?${params.toString()}`);
  },

  checkDuplicatePatients: (opts: { name?: string; phone?: string; mrn?: string; date_of_birth?: string }) => {
    const params = new URLSearchParams();
    if (opts.name) params.append("name", opts.name);
    if (opts.phone) params.append("phone", opts.phone);
    if (opts.mrn) params.append("mrn", opts.mrn);
    if (opts.date_of_birth) params.append("date_of_birth", opts.date_of_birth);
    return request<DuplicateCandidate[]>(`/workspace/patients/check-duplicates?${params.toString()}`);
  },

  registerWorkspacePatient: (payload: WorkspaceRegisterPayload) =>
    request<{ patient: Patient; encounter: Record<string, unknown> }>(`/workspace/patients/register`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createWorkspaceEncounter: (patientRef: string, payload: Record<string, unknown>) =>
    request<Record<string, unknown>>(`/workspace/patients/${encodeURIComponent(patientRef)}/encounters`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  convertOpdToIpd: (
    encounterId: number,
    payload: { admission_type?: string; reason_for_admission: string; ward: string; room?: string; bed: string; initial_assessment?: string }
  ) =>
    request<{ preserved_opd_encounter: Record<string, unknown>; new_ipd_encounter: { id: number } }>(
      `/encounters/${encounterId}/admit`,
      { method: "POST", body: JSON.stringify(payload) }
    ),

  dischargeEncounter: (
    encounterId: number,
    payload: { discharge_condition: string; discharge_advice?: string; follow_up_date?: string }
  ) =>
    request<Record<string, unknown>>(`/encounters/${encounterId}/discharge`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  completeOpdEncounter: (
    encounterId: number,
    payload: { clinical_assessment?: string; documented_diagnosis?: string; treatment_advice?: string; follow_up_date?: string; visit_status?: string }
  ) =>
    request<Record<string, unknown>>(`/encounters/${encounterId}/complete`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getEncounterAssignments: (encounterId: number) =>
    request<CareTeamMember[]>(`/encounters/${encounterId}/assignments`),

  assignClinicianToEncounter: (
    encounterId: number,
    payload: { professional_id: number; role_in_encounter: string; access_scope?: string }
  ) =>
    request<CareTeamMember>(`/encounters/${encounterId}/assignments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getNoteTemplates: () =>
    request<{ templates: Array<{ code: string; label: string; default_category: string }>; categories_360: Array<Record<string, unknown>> }>(
      `/workspace/note-templates`
    ),

  getEncounterNotes: (encounterId: number) =>
    request<ClinicalNoteItem[]>(`/encounters/${encounterId}/notes`),

  createEncounterNote: (
    encounterId: number,
    payload: { template_type: string; title: string; content: string; finalize?: boolean; master_category?: string }
  ) =>
    request<ClinicalNoteItem>(`/encounters/${encounterId}/notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  amendEncounterNote: (noteId: number, payload: { content: string; amendment_reason: string }) =>
    request<ClinicalNoteItem>(`/notes/${noteId}/amend`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getPatient360Overview: (patientRef: string, encounterId?: number) => {
    const qs = encounterId ? `?encounter_id=${encounterId}` : "";
    return request<Patient360Overview>(`/workspace/patients/${encodeURIComponent(patientRef)}/overview${qs}`);
  },

  getPatient360Categories: (patientRef: string, encounterId?: number) => {
    const qs = encounterId ? `?encounter_id=${encounterId}` : "";
    return request<Patient360CategoryItem[]>(`/workspace/patients/${encodeURIComponent(patientRef)}/categories${qs}`);
  },

  searchPatient360: (patientRef: string, query: string) =>
    request<PatientSearchHit[]>(`/workspace/patients/${encodeURIComponent(patientRef)}/search?q=${encodeURIComponent(query)}`),

  getPatientLongitudinal: (patientRef: string, mode = "complete", encounterId?: number) => {
    const params = new URLSearchParams({ mode });
    if (encounterId) params.append("encounter_id", String(encounterId));
    return request<LongitudinalRecordResponse>(
      `/workspace/patients/${encodeURIComponent(patientRef)}/longitudinal?${params.toString()}`
    );
  },

  getDatasetCatalog: () => request<Array<Record<string, unknown>>>(`/imports/catalog`),

  listDatasetImports: () => request<Array<Record<string, unknown>>>(`/imports`),

  validateDatasetImport: (payload: { adapter_type: string; dataset_name: string; payload_text: string }) =>
    request<Record<string, unknown>>(`/imports/validate`, {
      method: "POST",
      body: JSON.stringify({ ...payload, dry_run: true }),
    }),

  executeDatasetImport: (payload: { adapter_type: string; dataset_name: string; payload_text: string }) =>
    request<Record<string, unknown>>(`/imports`, {
      method: "POST",
      body: JSON.stringify({ ...payload, dry_run: false }),
    }),
};


