# Physician Identity, Session Authentication & Access Control (Demo)

## 1. Authentication
- `POST /api/v1/auth/login` issues an opaque server-side `PhysicianSession` bearer token.
- Identity is resolved only from the session; browser-supplied physician/org ids are never trusted.
- Local dev fallback: with no `Authorization` header and `AUTH_ENABLED=False`, requests resolve to the primary seeded cardiologist. Any supplied bearer token is validated strictly.
- Demo PIN for all seeded accounts is a non-production placeholder. See [ADR 0002](../adr/0002-demo-clinician-session-auth.md).

## 2. Seeded Demo Accounts (`backend/app/clinical_workspace/demo_seed.py`)

| Username | Display name | Role | Department | Scope | Review codes |
|---|---|---|---|---|---|
| `dr.sharma` | Dr. K. S. Sharma | `cardiologist` | Cardiology | Patients `MRN-SYN-3001..3018` (+ shared 3001, 3005, 3019) | I, K, L, M, V |
| `dr.menon` | Dr. Anita Menon | `cardiologist` | Cardiology | Patients `MRN-SYN-3019..3030` (+ shared 3001, 3005, 3019); `403` on Dr. Sharma's private patients | I, K, M, P |
| `dr.verma` | Dr. Rohit Verma | `duty_doctor` | Cardiology | Assigned IPD admissions | B, C, G, S |
| `rn.priya` | RN Priya Nair | `registered_nurse` | Cardiac Nursing | Assigned IPD nursing encounters | G, N |
| `dt.ananya` | Dt. Ananya Rao | `dietitian` | Clinical Nutrition | Assigned nutrition consults | O |
| `res.kiran` | Dr. Kiran Research | `other_authorized` (researcher) | Clinical AI Research | Org-wide read (`access_all_org_patients`) | — |
| `admin.his` | HIS System Admin | `other_authorized` (admin) | Cardiology | Org-wide directory and dataset imports | — |

## 3. Object-Level Rules (`app/clinical_workspace/auth.py`)
1. Cross-organization access is denied (`403`).
2. Unless `access_all_org_patients`, access requires `primary_physician_id` match or an active `CareTeamAssignment` on the patient/encounter.
3. On static hosting the UI shows the `SYNTHETIC STATIC DEMO MODE` banner; browser-local state provides no real access control.
