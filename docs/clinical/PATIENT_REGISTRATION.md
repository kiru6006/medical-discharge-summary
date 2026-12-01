# Patient Registration, IPD/OPD Management, Physician Dashboard & Patient 360° — Audit & Specification

> **Status:** Active Implementation (v3.2)
> **Scope:** Integrated HIS workflow enhancement over `cardio-summary-agent`

---

## 1. Existing Repository Audit & Implementation Gap Analysis

| Area | Existing Implementation | Reusable | Missing / Root-Cause Gap | Planned Enhancement |
|---|---|---|---|---|
| **GitHub Pages Static Deployment (`405` Bug)** | `.github/workflows/deploy.yml` deploys static React build to GitHub Pages; `api.ts` calls `/api/v1/patients/register` directly | Vite HashRouter SPA + `api.ts` | Static GitHub Pages rejects `POST /api/v1/*` with `405 Method Not Allowed` when no backend server is attached | Add configurable `VITE_API_BASE_URL` + automatic clearly-labeled `SYNTHETIC STATIC DEMO MODE` adapter (`staticDemoAdapter.ts`) for static GitHub Pages while preserving 100% live FastAPI backend execution locally/in prod |
| **Authentication & Physician Profiles** | Hardcoded header badge (`Dr. K. S. Sharma`), `AUTH_ENABLED=False` | `AuditService`, `settings` | No `Organization`, `Department`, `HealthcareProfessional`, server-side session token, or `CareTeamAssignment` access checks | Implement `Organization`, `Department`, `HealthcareProfessional`, `PhysicianSession`, `CareTeamAssignment`, `/api/v1/auth/login`, `/api/v1/physicians/me`, and server-side object-level authorization |
| **Physician Dashboard & Directory** | `DashboardPage.tsx` with 4 basic counters & card grid | Search input, routing | Missing physician-scoped counts (My Patients, Active IPD, Today's OPD, Follow-ups, Pending Reviews, Discrepancies), Table vs Compact toggle, multi-filter & provenance tags | Upgrade `DashboardPage.tsx` + `/api/v1/physicians/me/dashboard` & `/api/v1/physicians/me/patients` with live clickable counters, Table/Compact toggle, and server-side filtering |
| **Patient Registration & Separation** | `PatientRegistrationPage.tsx` + `POST /api/v1/patients/register` | `Patient`, `Encounter`, MRN generator | Missing pre-registration duplicate detection, provenance (`data_source`), language/relationship/allergies fields, new encounter creation on existing patient | Add duplicate check endpoint + enhanced registration supporting existing-patient encounter creation without duplicating `Patient` |
| **OPD & IPD Workflows** | `Encounter.encounter_type` (`inpatient` / `outpatient_consultation`) | `Encounter`, `ExaminationForm` | Missing `InpatientAdmission` (ward/room/bed, admission type, discharge), `OutpatientConsultation` (visit type, status transitions, follow-up), and **OPD-to-IPD conversion** preserving original OPD record | Add `InpatientAdmission`, `OutpatientConsultation`, controlled status transitions, `convert-to-ipd`, `admit`, `discharge`, and `complete` endpoints + UI modals |
| **Patient 360° & 31 Categories** | 12 horizontal tabs in `PatientDetailPage.tsx` + A–W workspace | All existing Summary, Labs, Exam, Meds, Docs, A–W, Daily, Review, Verification views | Missing grouped left sidebar for 31 clinical categories, Summary vs Detailed toggle per category, in-patient global search, manual clinical notes (11 templates + amendments), longitudinal multi-filter & `recharts` numeric trend plots | Upgrade `PatientDetailPage.tsx` into full **Patient 360° Workspace** with persistent header, grouped 31-category left nav, Summary/Detailed toggle, in-patient search, manual note templates, and dated numeric trend charts |
| **Datasets & Demo Seed** | 3 patients in `seed.py` | Seed pattern | Missing `Synthea`, `UCI Heart Disease CSV`, `FHIR`/`CSV` adapters with dry-run & codebook safety, provenance separation, 30 synthetic patients / 65+ encounters / 7 demo physician accounts | Build `backend/app/imports/` (`uci_heart_adapter.py`, `synthea_adapter.py`, `fhir_adapter.py`, `csv_adapter.py`, `validation.py`, `provenance.py`) + deterministic 30-patient / 7-account seed |

---

## 2. Patient Registration Rules

1. **Duplicate Prevention First:** Search by name, MRN, phone, or DOB before creating a new `Patient`. Matching candidates surface a duplicate warning allowing the clinician to either **Select Existing Patient & Create New Encounter** or explicitly confirm a distinct individual.
2. **Permanent Identity vs. Encounter Separation:** `Patient` holds permanent demographics and provenance (`SYNTHETIC`, `PUBLIC_DATASET`, `RESTRICTED_RESEARCH_DATASET`, `AUTHORIZED_CLINICAL_RECORD`, `MANUAL_ENTRY`). IPD/OPD status lives strictly on `Encounter`, `InpatientAdmission`, and `OutpatientConsultation`.
3. **No Fabricated Clinical Data:** Unknown allergies, surgical history, or risk factors remain `null` / undocumented. Registration never auto-generates a clinical diagnosis.
