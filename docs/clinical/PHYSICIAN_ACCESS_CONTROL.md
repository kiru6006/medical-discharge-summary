# Physician Identity, Session Authentication & Object-Level Access Control

## 1. Clinician Authentication (`POST /api/v1/auth/login`)
- Authenticates `HealthcareProfessional` accounts and issues an opaque server-side `PhysicianSession` bearer token (`Authorization: Bearer <token>`).
- Backend never trusts browser-supplied `physician_id` or `organization_id` headers for access decisions; identity is resolved strictly from `PhysicianSession`.
- Local dev compatibility: when `AUTH_ENABLED=False` and no `Authorization` header is sent, requests resolve to the primary seeded cardiologist so legacy integration tests remain unbroken; whenever a `Bearer` token is sent, strict validation and object-level checks apply.

## 2. Demo Clinician Accounts
| Username | Name | Role | Access Scope |
|---|---|---|---|
| `dr.sharma` | Dr. K. S. Sharma | Senior Cardiologist | Assigned patients & shared cardiology encounters |
| `dr.menon` | Dr. A. R. Menon | Interventional Cardiologist | Assigned patients & Cath Lab consults (`403` on Dr. Sharma's private patients) |
| `dr.verma` | Dr. R. Verma | Duty Physician | Assigned IPD ward admissions |
| `rn.priya` | RN Priya Nair | Cardiac Nurse | Assigned IPD nursing care encounters |
| `dt.ananya` | Dt. Ananya Rao | Clinical Dietitian | Assigned nutrition consult encounters |
| `res.kiran` | Dr. Kiran Dev | Clinical AI Researcher | Research evaluation & org-wide read verification |
| `admin.his` | HIS System Admin | Hospital Administrator | Organization-wide directory & dataset import administration |

## 3. Object-Level Authorization Rules (`app/clinical_workspace/auth.py`)
1. **Organization Isolation:** Cross-organization patient or encounter access is always denied (`403 Forbidden`).
2. **Patient & Encounter CareTeam Check:** Unless `clinician.access_all_org_patients` is `True`, access requires either `patient.primary_physician_id == clinician.id`, `encounter.primary_physician_id == clinician.id`, or an active `CareTeamAssignment` row linking `clinician.id` to the patient/encounter.
3. **Static Hosting Boundary:** On static GitHub Pages (`*.github.io` with no backend configured), the UI displays a prominent amber `SYNTHETIC STATIC DEMO MODE` banner clarifying that browser-local demo state is non-clinical and never provides production healthcare security.
