# UI Specification — React Frontend

> **Status:** FINALIZED — v2.5 (Category Mapping, Hospital Source Detection & Doctor Confirmation Gate)
> **Framework:** React 18 + TypeScript + Vite
> **Components:** shadcn/ui + Tailwind CSS
> **State:** Zustand (stores) + TanStack Query (server state)

---

## 1. Design System & Design Tokens

### 1.1 Color Palette (Medical-Grade)

```
Background:        #FFFFFF / #F8FAFC (slate-50 for sections)
Text Primary:      #0F172A (slate-900)
Text Secondary:    #64748B (slate-500)
Border:            #E2E8F0 (slate-200)

Status & Priority Colors:
  Critical (Red):  #DC2626 (red-600)   - 4px left border & alert chips
  High (Amber):    #D97706 (amber-600) - 4px left border
  Medium (Yellow): #EAB308 (yellow-500)- 4px left border
  Standard (Green):#16A34A (green-600) - 4px left border
  Info / Edit:     #2563EB (blue-600)  - focus rings, "Edited ✏️" badges
  External Record: #7C3AED (purple-600)- external document tags
```

---

## 6. NEW in v2.3 & v2.4 — Document Pipeline & Lab Card UI Enhancements

### 6.1 Document Upload Status & Action Chips (`DocumentList.tsx`)
Each document card in the Documents tab displays extraction telemetry:
- ✅ **`Extracted (N items)`** (Green `bg-emerald-950/60 text-emerald-400 border-emerald-800`): Successful verification.
- ⚠️ **`Warnings (M)`** (Amber `bg-amber-950/60 text-amber-400 border-amber-800`): Extracted, but with sanity/unit flags.
- ❌ **`Extraction Failed`** (Red `bg-red-950/60 text-red-400 border-red-800`): Non-medical, empty, or unreadable scan.
- 🔄 **`Re-extract` Button**: Calls `POST /documents/:id/re-extract` to retry extraction with updated parser heuristics.

### 6.2 Summary Generation Gate & Partial Data Warnings
- **Summary Generation Blocker**: If 100% of uploaded documents have `extraction_status="failed"` or zero extracted clinical data exists, the **"Generate Discharge / Consultation Summary"** button is disabled with tooltip: *"Cannot generate summary — no valid medical data extracted from uploaded documents."*
- **Partial Data Banner**: If some documents failed while others succeeded: *"⚠️ Summary generated from N of M documents. K documents had extraction failures."*

### 6.3 Category-Grouped Lab Card & Visual Reference Bars (`LabTableEditor.tsx`, `SummaryCard.tsx`)
- **10 Collapsible Clinical Panels**:
  - 🫀 Cardiac Markers (`Troponin`, `CK-MB`, `BNP`)
  - 🩸 CBC (`Hb`, `WBC`, `Platelets`, `RBC`, `PCV`)
  - 🧪 Renal Function (`Creatinine`, `BUN`, `eGFR`, `Uric Acid`)
  - ⚗️ Liver Function (`AST`, `ALT`, `ALP`, `Bilirubin`, `Albumin`)
  - 🔬 Lipid Profile (`Total Cholesterol`, `LDL`, `HDL`, `Triglycerides`)
  - ⚡ Electrolytes (`Sodium`, `Potassium`, `Chloride`, `Calcium`, `Magnesium`)
  - 🦋 Thyroid (`TSH`, `T3`, `T4`)
  - 🩹 Coagulation (`PT`, `INR`, `aPTT`)
  - 🧬 Diabetes (`FBS`, `PPBS`, `HbA1c`)
  - 🔗 Iron Studies (`Serum Iron`, `TIBC`, `Ferritin`)
- **Abnormality Indicators**: `▲` (high), `▼` (low), `▲▲` (critical high), `▼▼` (critical low).
- **Visual Horizontal Range Bar**: Inline visual bar indicating where the patient's value lies relative to the lower and upper reference bounds (green in-range, amber near cutoff, red out-of-range).
- **Missing Expected Tests Section**: Below the table, displays non-blocking informational cards for unextracted cardiac tests.
- **Extraction Warning Banners**: Flags any numerical sanity warnings with direct links to view source documents.

### 1.2 Typography & Sizing

```
Font:              Inter, Outfit
Heading 1:         24px, semibold
Heading 2:         18px, semibold
Body:              14px, regular
Small/Label:       12px, medium
Monospace:         JetBrains Mono (MRN, lab values, dosages)
```

---

## 2. Application Shell & Critical Alerts Bar

```
┌────────────────────────────────────────────────────────────────────────┐
│  🫀 CardioAgent   Cardiology EHR Agent                  [Dr. Sharma] ⚙️ │
├───────────┬────────────────────────────────────────────────────────────┤
│           │  PATIENT HEADER (Name, MRN, Age, Gender, Referral, Ins)    │
│           ├────────────────────────────────────────────────────────────┤
│  🏠 Home  │ 🚨 CRITICAL ALERTS BAR (Sticky, Multi-tab, Read-only)      │
│           │ [🩸 Trop I: 3.4 ↑] [📈 Creat: +0.4 ↑] [⚠️ 2 Flags] [❌ Statin]│
│  ➕ Register├────────────────────────────────────────────────────────────┤
│           │ [ 📑 Summary ] [ 📁 Docs ] [ 🩺 Exam ] [ 💊 Meds ] [ ⏳ Time]│
│  👥 Patients│                                                          │
│           │                      TAB CONTENT AREA                      │
│  🛡️ Audit  │                                                          │
└───────────┴────────────────────────────────────────────────────────────┘
```

### 2.1 Critical Alerts Bar Component (`CriticalAlertsBar.tsx`) [NEW in v2.2]

- **Position**: Sticky bar rendered directly between the Patient Header and the Tab Navigation.
- **Persistence**: Visible across all tabs (**Summary**, **Documents**, **Examination**, **History**, **Medications**, **Timeline**, **Audit**).
- **Read-Only**: Auto-derived by backend Node 9 from extracted clinical data, lab deltas, and quality checks.
- **Pill Chips**:
  - `🔴 Critical Lab Outlier`: e.g., `🩸 Trop I: 3.4 ng/mL (>2x URL) ↑` (Red background `bg-red-950/80 text-red-300 border-red-800`).
  - `🔴 Critical Lab Delta`: e.g., `📈 Creatinine: +0.4 mg/dL ↑` (Red background).
  - `🟠 Unresolved [VERIFY] Flags`: e.g., `⚠️ 2 Unresolved Flags` (Amber background `bg-amber-950/80 text-amber-300 border-amber-800`).
  - `🟠 Post-ACS Guideline Gaps`: e.g., `❌ Missing High-Intensity Statin` (Amber background).
- **Chip Structure**: `[Icon] + [Label] + [Value] + [Trend Arrow ↑ ↘ ↓]`.

---

## 3. Page & Tab Specifications

### 3.1 Dashboard Page (`/`) & Registration Page (`/patients/register`)
*(Standard patient list, fuzzy search, walk-in registration with auto MRN `MRN-YYYY-NNNN`)*

### 3.2 Patient Detail Page (`/patients/:mrn`) & Tab Navigation
Contains 7 tabs: **Summary**, **Physical Exam**, **History & Ext**, **Documents**, **Medications**, **Timeline**, **Audit Log**.

---

### 3.3 Summary Tab with Priority-Categorized Cards (`SummaryCardGrid.tsx`) [NEW in v2.2]

Replaces flat markdown view with an interactive **Priority Lane Card System**:

```
┌────────────────────────────────────────────────────────────────────────┐
│  Sort: [ By Priority ▾ ]                [ 🔄 Regenerate ] [ 🔒 Approve ]│
├────────────────────────────────────────────────────────────────────────┤
│ 🔴 CRITICAL PRIORITY                                                   │
│ ┌──────────────────────────────────┐ ┌───────────────────────────────┐ │
│ │ 🔴 Primary Diagnosis             │ │ 🔴 Medications at Discharge   │ │
│ │ Acute STEMI - Anterior Wall      │ │ 1. Ecosprin 150mg OD          │ │
│ │ 🔗 2 citations • Conf: 98%       │ │ 2. Brilinta 90mg BD           │ │
│ │ 🖱️ Click card to edit            │ │ 🖱️ Click card to edit        │ │
│ └──────────────────────────────────┘ └───────────────────────────────┘ │
│ ┌──────────────────────────────────┐                                   │
│ │ 🔴 Critical Labs (Auto-promoted) │                                   │
│ │ ⚠️ [VERIFY: Peak CK-MB 48 U/L]   │                                   │
│ └──────────────────────────────────┘                                   │
├────────────────────────────────────────────────────────────────────────┤
│ 🟠 HIGH PRIORITY                                                       │
│ ┌──────────────────────────────────┐ ┌───────────────────────────────┐ │
│ │ 🟠 Procedures Performed          │ │ 🟠 Key Imaging (Echo + Cath)  │ │
│ │ Primary PCI to LAD with DES      │ │ LVEF: 45%, Ant Hypokinesia    │ │
│ └──────────────────────────────────┘ └───────────────────────────────┘ │
├────────────────────────────────────────────────────────────────────────┤
│ 🟡 MEDIUM PRIORITY                                                     │
│ ┌──────────────────────────────────┐ ┌───────────────────────────────┐ │
│ │ 🟡 Hospital Course               │ │ 🟡 Lab Summary (Admit vs Dis) │ │
│ └──────────────────────────────────┘ └───────────────────────────────┘ │
├────────────────────────────────────────────────────────────────────────┤
│ 🟢 STANDARD PRIORITY                                                   │
│ ┌──────────────────────────────────┐ ┌───────────────────────────────┐ │
│ │ 🟢 Follow-up Plan                │ │ 🟢 Warning Signs & Education  │ │
│ └──────────────────────────────────┘ └───────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────┘
```

#### 3.3.1 Priority Assignment per Card
- 🔴 **CRITICAL** (`border-l-4 border-l-red-600`): Primary Diagnosis, Medications at Discharge / Prescribed, Critical Lab Values, **plus any card with unresolved `[VERIFY]` flags** (`auto_promoted=true`).
- 🟠 **HIGH** (`border-l-4 border-l-amber-600`): Procedures Performed, Key Imaging (Echo + Cath), Comorbidities, Risk Scores (CHA2DS2-VASc / TIMI / GRACE).
- 🟡 **MEDIUM** (`border-l-4 border-l-yellow-500`): Hospital Course narrative, Lab Summary table, Secondary Diagnoses.
- 🟢 **STANDARD** (`border-l-4 border-l-green-600`): Follow-up Plan, Condition at Discharge, Warning Signs, Patient Education, Referral Back.

#### 3.3.2 Sort Control
Dropdown at top: `Sort: [ By Priority ▾ ]` vs `Sort: [ By Section Order ▾ ]`.

#### 3.3.3 Visual States of a Card
1. **VIEW (Default)**: White/dark slate background, 4px priority left border, confidence score in bottom-right, clickable hover transition, subtle `"🖱️ Click card to edit"` hint text (disappears after first use via localStorage).
2. **EDITING**: Card expands inline with `ring-2 ring-blue-500 bg-slate-900/90`. **All sibling cards dim to `opacity-50` and become non-clickable**.
3. **EDITED**: Collapsed with an `"Edited ✏️"` badge (`bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300`).
4. **APPROVED**: Locked with `"Approved 🔒"` badge, non-clickable, no hover effect.

---

### 3.4 Specialized Inline Card Editors (`CardEditor.tsx`) [NEW in v2.2]

When a card enters edit mode, it renders one of four type-specific inline editors:

```
┌────────────────────────────────────────────────────────────────────────┐
│ 🔴 EDITING: Medications at Discharge ✏️                                 │
│ ┌────────────────────────────────────────────────────────────────────┐ │
│ │ Drug Name   Generic Name   Dose    Freq   Route   Status   Actions │ │
│ │ [Ecosprin ] [Aspirin     ] [150mg] [OD ▾] [Oral▾] [Mod ▾]  [🗑️]    │ │
│ │ [Brilinta ] [Ticagrelor  ] [90mg ] [BD ▾] [Oral▾] [New ▾]  [🗑️]    │ │
│ │ ------------------ Stopped Medications --------------------------- │ │
│ │ [Metolar  ] [Metoprolol  ] [25mg ] [OD ▾] [Oral▾] [Stop▾] [🗑️]    │ │
│ └────────────────────────────────────────────────────────────────────┘ │
│ [+ Add Medication Row]                                                 │
│                                                                        │
│ 🛡️ Post-ACS Guideline Compliance:                                     │
│ ✅ DAPT (Aspirin + Ticagrelor)   ✅ High-Intensity Statin (Atorva 80) │
│ ✅ Beta-Blocker (Metoprolol 50)  ✅ ACEi/ARB (Ramipril 2.5)           │
│                                                                        │
│ ⚠️ Unresolved Flags:                                                   │
│ [x] Mark as verified (I confirm this dose is clinically accurate)      │
│                                                                        │
│ 🔗 Grounding Citations (2 sources) [▾ Expand Snippets]                 │
│                                                                        │
│ Last edited: 10 mins ago • Confidence: 96%                             │
│                                     [ ↩️ Restore ] [ ✕ Cancel ] [ 💾 Save ]│
└────────────────────────────────────────────────────────────────────────┘
```

#### 3.4.1 Editor Types:
1. **`TextEditor.tsx`**: Auto-expanding textarea for free-text sections (`primary_diagnosis`, `hospital_course`, `follow_up_plan`, `warning_signs`, etc.).
2. **`MedTableEditor.tsx`**: Editable table cells with dropdown selectors for Frequency (`OD`, `BD`, `TID`, `QID`, `SOS`, `HS`), Route (`Oral`, `IV`, `SC`, `IM`, `SL`), and Status (`Continued`, `New`, `Modified`, `Stopped`). Features a `[+ Add Medication]` button and dashed strikethrough divider for stopped drugs.
3. **`LabTableEditor.tsx`**: Inline table for lab investigations with baseline vs discharge values and abnormal range flags.
4. **`ImagingFormEditor.tsx` / `ProcedureFormEditor.tsx`**: Structured forms with dedicated inputs for LVEF%, Wall Motion, Valves, Cath findings, and Stents.

#### 3.4.2 Editor Features:
- **`VerifyFlagResolver`**: Amber alert box with checkbox `"☐ Mark as verified"`. Checking it calls `POST /verify-flag` and re-evaluates card priority.
- **`GuidelineCheckDisplay`**: Visual checklist of the 4 post-ACS guideline pillars (DAPT, Statin, Beta-Blocker, ACEi/ARB).
- **Keyboard Shortcuts**: `⌘S` / `Ctrl+S` saves changes; `Escape` cancels edit mode.
- **Restore Original**: `↩️ Restore Original` button reverts card to AI-generated baseline.

---

## 4. Component Tree & Hierarchy

```
App
├── AppShell
│   ├── NavigationSidebar
│   └── Outlet
│       ├── DashboardPage
│       │   ├── PatientSearch
│       │   └── PatientCard
│       ├── PatientRegistrationPage [NEW in v2.1]
│       └── PatientDetailPage
│           ├── PatientHeader
│           ├── CriticalAlertsBar [NEW in v2.2]
│           └── Tabs (Summary, Exam, History, Docs, Meds, Timeline, Audit)
│               ├── SummaryView [UPDATED in v2.2]
│               │   ├── SummaryCardGrid [NEW in v2.2]
│               │   │   ├── PriorityBadge [NEW in v2.2]
│               │   │   └── SummaryCard [NEW in v2.2]
│               │   │       ├── CardMetadata [NEW in v2.2]
│               │   │       ├── EvidencePopover [UPDATED in v2.2]
│               │   │       └── CardEditor (when active) [NEW in v2.2]
│               │   │           ├── TextEditor [NEW in v2.2]
│               │   │           ├── MedTableEditor [NEW in v2.2]
│               │   │           ├── LabTableEditor [NEW in v2.2]
│               │   │           ├── ImagingFormEditor [NEW in v2.2]
│               │   │           ├── ProcedureFormEditor [NEW in v2.2]
│               │   │           ├── VerifyFlagResolver [NEW in v2.2]
│               │   │           └── GuidelineCheckDisplay [NEW in v2.2]
│               │   └── ApprovalBar [UPDATED in v2.2]
│               ├── ExaminationForm [NEW in v2.1]
│               ├── MedicalHistoryView [NEW in v2.1]
│               ├── UploadZone & DocumentList
│               ├── MedTable & TimelineView
│               └── AuditLog
```

---

## 5. State Management (Zustand Stores)

### 5.1 `summaryStore.ts` Additions [NEW in v2.2]

```typescript
interface SummaryState {
  summary: DischargeSummary | null;
  editingCardKey: string | null;  // Only one card can be edited at a time
  sortBy: 'priority' | 'section_order';
  
  setEditingCard: (key: string | null) => void;
  setSortBy: (sort: 'priority' | 'section_order') => void;
  updateSectionContent: (sectionKey: string, content: string) => Promise<void>;
  resolveFlag: (sectionKey: string, flagText: string) => Promise<void>;
  restoreOriginalSection: (sectionKey: string) => Promise<void>;
}
```

---

## 7. NEW in v2.5 — Extraction Review Modal, Hospital Provenance & Category Completeness Dashboard

### 7.1 Extraction Review Modal (`ExtractionReviewModal.tsx`)
- **Trigger**: Opens automatically after document upload/extraction, or via "Review Extracted Data" buttons in `DocumentList.tsx`.
- **Category Grouping**: Displays extracted clinical items categorized by target summary cards (`Key Imaging`, `Medications`, `Lab Summary`, `Procedures`, `Diagnoses`).
- **Permission Actions**:
  - Checkbox to select/deselect items for inclusion.
  - **"Accept"** / **"Reject"** buttons per item (with optional rejection note).
  - **Inline Value Editor**: Allows modifying extracted clinical values directly in place prior to confirmation.
  - **"Accept All"**: One-click bulk acceptance for all extracted data points in the document.

### 7.2 Category Completeness Dashboard (`CategoryCompletenessDashboard.tsx`)
- **Location**: Sticky banner immediately above the "Generate Summary" button in `SummaryView.tsx`.
- **Visual Card Categories**: Displays tiles for all 10 priority card categories with status pills:
  - 🟢 **Found**: Data extracted from 1+ documents.
  - 🟡 **Partial**: Minimal data or pending doctor review.
  - ⚪ **Missing**: No data found (informational, not a hard blocker).
- **Hospital Provenance Chips**: Displays hospital badges (e.g. `Apollo Chennai (2)`, `SIMS Hospital [External] (1)`) indicating which institutions contributed to each card category.

### 7.3 Hospital Source Tags & Interactive Popover (`HospitalSourceTag.tsx`)
- **Visual Badges**:
  - `[🏥 Apollo Hospitals, Chennai]` (Blue badge for Home Hospital).
  - `[🏢 SIMS Hospital (External)]` (Purple badge for External Facility).
- **Popover**: Clicking any hospital chip displays facility metadata (City, Type, Detection Method, Date of Investigation) and allows changing the hospital source via `POST /documents/:id/set-hospital`.

### 7.4 System Settings & Home Hospital Configuration (`SettingsPage.tsx`)
- Configurable settings form to set `home_hospital_name` and `home_hospital_city`, defining the default internal facility.

