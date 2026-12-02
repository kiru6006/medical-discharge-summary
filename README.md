# 🫀 Cardio Discharge Summary AI Agent

An enterprise-grade, multi-agent clinical workflow platform that transforms multi-source electronic health records, lab reports, cath lab imaging, bedside physical examinations, and ECG telemetry into structured, guideline-concordant, priority-categorized cardiology discharge and consultation summaries.

![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=flat-square&logo=typescript&logoColor=white)
![React 18](https://img.shields.io/badge/React_18-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat-square&logo=tailwind-css&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)

---

## 🌟 Key Features

### 1. 🚨 Critical Alerts Bar
- Real-time sticky clinical safety bar displaying lab values exceeding 2x Upper Reference Limits (e.g., peak Troponin-I, BNP), significant renal deltas (Creatinine delta $\ge 0.3\,\text{mg/dL}$), active `[VERIFY]` tags, and guideline gaps.
- One-click interactive jump navigation directly focusing the relevant summary card with visual focus rings.

### 2. 🗂️ 4-Lane Priority Summary Cards
- Summaries organized into intuitive clinical priority lanes:
  - 🔴 **Critical Priority:** Primary Diagnosis, Discharge Medications, Critical Labs, Auto-Promoted cards with unresolved `[VERIFY]` flags.
  - 🟠 **High Priority:** Interventional Procedures (PCI, CABG), Echo & Angiography findings, Comorbidities, Assessment.
  - 🟡 **Medium Priority:** Hospital Course, Laboratory Profiles, Secondary Diagnoses, Physical Examination.
  - 🟢 **Standard Priority:** Condition at Discharge, Follow-Up Plan, Warning Signs, Referrals.
- Dynamic layout toggle between **Priority Lane View** (2-column responsive layout) and **Section Order View** (1 → 11 standard sequence).

### 3. ✍️ In-Place Inline Clinical Editors
- Focus-enhancing inline editing with ambient sibling dimming:
  - **Medication Table Editor:** Tabular grid with frequency, dosage, route, and status dropdowns (`Continued`, `New`, `Modified`, `Stopped`).
  - **Lab Table Editor:** Structured admission vs. discharge comparisons with URL flags.
  - **Echo & Cath Form Editor:** Dedicated inputs for LVEF %, regional wall motion abnormalities, valve lesions, and coronary artery stenosis (LAD, LCX, RCA).
  - **PCI Procedure Editor:** Interventional details for access sheath, target vessel, stent type/dimension, and final TIMI flow.
  - **Narrative Markdown Editor:** Auto-resizing textarea with keyboard shortcuts (`⌘S` / `Ctrl+S` to save, `Esc` to cancel).

### 4. 🔍 One-Click `[VERIFY]` Flag Resolution & Auto-Demotion
- Automated detection of ambiguous extracted data points tagged with `[VERIFY: ...]` tags.
- Dedicated physician resolution dialog to review source context and confirm true clinical values.
- Automatic demotion of cards back to their natural priority tier once all flags within the section are cleared.

### 5. 🛡️ 4-Pillar Post-ACS Guideline Validator
- Automatic compliance checking against ACC/AHA post-ACS guideline-directed medical therapy (GDMT):
  1. Dual Antiplatelet Therapy (DAPT - Aspirin + P2Y12 inhibitor)
  2. High-Intensity Statin (Atorvastatin 80mg / Rosuvastatin 40mg)
  3. Beta-Blocker (Metoprolol succinate, Carvedilol, Bisoprolol)
  4. ACEi / ARB / ARNI for LVEF $\le 40\%$ or hypertension/diabetes

### 6. 📋 Walk-In Patient Registration & Physical Exam Intake
- First-time patient registration with automatic MRN generation (`MRN-YYYY-NNNN`).
- Comprehensive bedside physical examination intake (vitals, auto BMI calculation, JVP, chest auscultation, peripheral edema, cardiac murmurs) feeding directly into the summary pipeline.
- Multi-source document intake supporting PDF upload, OCR text parsing, and lab timeline reconciliation.

### 7. 🔒 Clinician Approval & Full Audit Trail
- Multi-step validation preventing summary sign-off with unresolved critical flags.
- Complete versioned audit log tracking every physician edit with field-level diffs and timestamps.
- Export options to PDF and JSON formats.

---

## 📸 Visual Use Case Gallery

For a comprehensive guide covering each clinical flow, see the [Visual Use Case Documentation (docs/SCREENSHOTS.md)](docs/SCREENSHOTS.md).

| 🫀 Clinical Dashboard (UC-00) | 📑 11-Section Discharge Summary (UC-02) |
|---|---|
| ![Clinical Dashboard](docs/screenshots/uc00_cardiology_dashboard.png) | ![Discharge Summary](docs/screenshots/uc02_ai_discharge_summary.png) |

| 💊 Medication Reconciliation (UC-06) | ⏳ Longitudinal Milestone Timeline (UC-03) |
|---|---|
| ![Medication Reconciliation](docs/screenshots/uc06_medication_reconciliation.png) | ![Timeline](docs/screenshots/uc03_clinical_timeline.png) |

| 🔄 Cross-Hospitalization Comparison (UC-04) | ✍️ Doctor Review & Approval Gate (UC-08) |
|---|---|
| ![Visit Compare](docs/screenshots/uc04_longitudinal_visit_compare.png) | ![Doctor Review](docs/screenshots/uc08_doctor_approval_gate.png) |

| 🧪 Cardiology Lab Panel (UC-13) | 🛡️ Immutable Audit Trail (UC-09) |
|---|---|
| ![Lab Panel](docs/screenshots/uc13_cardiology_lab_panel.png) | ![Audit Trail](docs/screenshots/uc09_clinical_audit_trail.png) |

---

## 🏗️ Architecture & Technology Stack

```
cardio-discharge-summary-ai-agent/
├── backend/                  # FastAPI 0.111+ Application
│   ├── agents/               # Clinical LangGraph / multi-agent extractors & prompts
│   ├── alembic/              # Database migration versions (head: 6b1c2d3e4f5a)
│   ├── app/
│   │   ├── clinical_workspace/    # HIS auth, IPD/OPD, notes, Patient 360°, demo seed
│   │   ├── clinical_intelligence/ # Multiformat parsers, A–W extraction, physician review
│   │   ├── verification/          # Claim extraction, evidence retrieval, benchmarks
│   │   ├── imports/               # UCI Heart, Synthea, FHIR R4 provenance adapters
│   │   ├── models/                # SQLAlchemy 2.0 ORM data models
│   │   ├── routes/                # REST API endpoints
│   │   └── services/              # Core summary, audit, extraction & guideline services
│   └── tests/                # Pytest test suite (74 automated tests)
├── frontend/                 # React 18.3.1 + Vite + TypeScript
│   └── src/
│       ├── components/       # Patient 360°, clinical intelligence, priority cards, editors
│       ├── pages/            # Physician dashboard, Patient 360°, registration, reviews, research
│       └── services/         # API client + static GitHub Pages synthetic demo adapter
├── docs/                     # 5-tier numbered pods (00–05), ADRs, screenshots & archive (see docs/README.md)
├── eval/                     # Clinical evaluation benchmarks & ground-truth validation
└── scripts/                  # Dev/prod startup, demo seed & Playwright screenshot scripts
```

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, Canvas Confetti.
- **Backend:** FastAPI, Python 3.11+, SQLAlchemy 2.0 (Async), SQLite / PostgreSQL, PyMuPDF, Alembic, Pydantic v2.
- **AI / Multi-Agent Engine:** Structured prompt pipelines for clinical extraction, verification tagging, and 4-pillar guideline validation.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11 or higher
- Node.js 18+ and `npm`
- `git`

### Quick Start (Local Development)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/kiru6006/cardio-discharge-summary-ai-agent.git
   cd cardio-discharge-summary-ai-agent
   ```

2. **Install dependencies:**
   ```bash
   make install
   ```

3. **Run database migrations and seed demo data:**
   ```bash
   make migrate
   make seed
   ```

4. **Launch the full stack application:**
   ```bash
   make dev
   ```
   - Frontend: `http://localhost:5173`
   - Backend API Docs (Swagger UI): `http://localhost:8000/docs`

---

## 🧪 Testing & Verification

Run the comprehensive automated test suite:
```bash
make test
```

Build and validate the frontend bundle:
```bash
cd frontend && npm run build
```

Run clinical evaluation metrics:
```bash
make eval
```

---

## 📜 License

This project is licensed under the MIT License.
