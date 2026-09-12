# Project Execution Plan

> **Status:** FINALIZED — v2.2 (Priority-Based Summary Cards & Inline Edit Mode)
> **Duration:** 18 working days (Includes Phase 1–3, v2.1 Extensions + v2.2 Priority Card System)
> **Tool:** Claude Code
> **Quality Gates:** 3 checkpoints

---

## Phase 1: Foundation (Days 1–5)

### Day 1 — Scaffold + DB
- Monorepo setup: FastAPI + React 18 + Vite + Tailwind CSS + shadcn/ui.
- SQLAlchemy 2.0 ORM models, Alembic migrations, `make dev`.

### Day 2 — CRUD API + Repository
- BaseRepository, PatientRepository, EncounterRepository, AuditService.

### Day 3 — Document Upload + Text Extraction
- PyMuPDF PDF parsing + Pillow/Tesseract OCR pipeline.

### Day 4 — LangGraph Nodes 1-3 (PII + Classify + Extract)
- Node 1 PII scrub, Node 2 document classifier, Node 3 clinical extraction with Indian generic mapping.

### Day 5 — 🚧 QUALITY GATE 1
- Evaluation on de-identified test cardiology cases (`eval/run_eval.py`). Score threshold $\ge 80\%$.

---

## Phase 2: Core AI + API (Days 6–9)

### Day 6 — LangGraph Nodes 4-6 (Meds + Timeline + Risk)
- Node 4 medication reconciliation, Node 5 timeline builder, Node 6 TIMI/CHA₂DS₂-VASc risk calculation.

### Day 7 — LangGraph Nodes 7-10 (Summary + Evidence + Quality Check + PII)
- Node 7 11-section discharge summary, Node 8 evidence linker, Node 9 quality checks & priority classification, Node 10 PII restoration.

### Day 8 — Remaining API Endpoints
- Summary CRUD, priority cards & table patch support, PDF export, medication diffing, audit queries.

### Day 9 — 🚧 QUALITY GATE 2: End-to-End Pipeline
- Full backend validation: upload $\rightarrow$ extract $\rightarrow$ reconcile $\rightarrow$ summarize $\rightarrow$ approve $\rightarrow$ PDF.

---

## Phase 3: React Frontend & Priority Cards (Days 10–15)

### Day 10 — Shell + Dashboard + Search
- AppShell, PatientSearch (⌘K), PatientCard grid, QuickStats, routing.

### Day 11 — Patient Detail + Documents + Upload
- PatientHeader, UploadZone (react-dropzone), DocumentList, ExtractionStatus drawer.

### Day 12 — Priority Summary Cards Grid & Editors (NEW in v2.2)
- Sticky `CriticalAlertsBar` (critical labs >2x URL, deltas, verify counts, guideline gaps).
- `SummaryCardGrid` with 4 priority lanes (🔴 CRITICAL, 🟠 HIGH, 🟡 MEDIUM, 🟢 STANDARD) and Sort Toggle (Priority / Section Order).
- 4 Type-specific editors: `TextEditor`, `MedTableEditor` (dropdowns + add row + stopped strikethrough), `LabTableEditor`, `ImagingFormEditor` / `ProcedureFormEditor`.
- `VerifyFlagResolver` (one-click flag resolution + auto-demotion) and `GuidelineCheckDisplay`.

### Day 13 — Edit Mode State Polish & Interaction Buffer (NEW in v2.2)
- Card inline expansion with sibling dimming (`opacity-50`) and single-card edit guard in `summaryStore`.
- Keyboard bindings: `⌘S`/`Ctrl+S` save, `Esc` cancel, `↩️ Restore Original`.
- "Edited ✏️" badges and local-storage guided click-to-edit hints.

### Day 14 — Timeline + Medications + Compare
- Vertical TimelineView, 4-Pillars MedTable, CompareVisitsPage, AuditPage.

### Day 15 — Polish + Shortcuts + Error States
- Keyboard shortcuts, loading skeletons, responsive layout, toasts.

---

## Phase 4: Outpatient, External Records & System Validation (Days 16–18)

### Day 16 — Patient Registration & External Records Intake (UC-10, UC-11)
- `/patients/register` walk-in registration with auto MRN `MRN-YYYY-NNNN`.
- External document tagging (`source_hospital`, `document_date`, `is_external=true`) & History tab.

### Day 17 — Physical Exam Form & Consultation Summary Workflow (UC-12)
- `ExaminationForm` (vitals, BMI calculation, cardiac/respiratory findings).
- 10-section Outpatient Consultation Summary LangGraph workflow & prompt generator.

### Day 18 — 🚧 QUALITY GATE 3: Full Inpatient & Outpatient System Test

```
□ UC-10: Register walk-in patient -> Auto MRN generated -> Initial encounter created
□ UC-11: Upload external documents (Echo, Cath from outside hospital) with source hospital tag
□ UC-01: Upload current encounter records
□ UC-12: Enter physical examination findings -> Generate Consultation Summary
□ UC-02: Generate Inpatient Discharge Summary
□ NEW: Critical Alerts Bar displays outlier lab chips and guideline gaps
□ NEW: SummaryCardGrid renders 4 priority lanes with 2-column responsive layout
□ NEW: Clicking card opens inline editor with sibling dimming; MedTable has dropdowns
□ NEW: Resolving [VERIFY] flag recalculates card priority; ⌘S saves; Restore resets
□ UC-03: Longitudinal timeline displays external events with badge
□ UC-04: Compare visits diffs
□ UC-06: 4-Pillars medication check
□ UC-07: Grounded evidence citations clickable
□ UC-08: Approve and download official PDF
□ UC-09: Audit log tracks registration, external uploads, exam saves, edits, and approvals
```
