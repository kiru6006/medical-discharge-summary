# Implementation Status & Validation Matrix

> **Version:** v3.2 · **Backend:** 74/74 pytest PASS · **Frontend:** `tsc && vite build` PASS · **Migrations:** Alembic head `6b1c2d3e4f5a` (after `5a9b3c4d5e6f`) · **Seed:** 1 org, 6 departments, 7 clinicians, 30 synthetic patients, 72 encounters.

| Capability | Status | Evidence |
|---|---|---|
| GitHub Pages `405` fix via labelled synthetic fallback | Done | `frontend/src/services/api.ts`, `staticDemoAdapter.ts`, `Header.tsx`; ADR 0001 |
| Clinician session auth, 7 demo accounts | Done | `clinical_workspace/auth.py`; ADR 0002 |
| Object-level authorization (`403`) | Done | scenario 5, 6 |
| Dashboard counters and directory filters | Done | `service.py`, `DashboardPage.tsx`; scenarios 1, 3; regression `pending_review` |
| Duplicate-guarded, atomic registration | Done | scenarios 2, 13; atomicity regression |
| OPD/IPD lifecycle, guarded transitions | Done | scenarios 3, 4, 14, 15; double-discharge/convert regressions |
| Care team assignment | Done | scenario 5 |
| Patient 360° (31 categories, summary/detailed) | Done | scenarios 8, 9, 11, 18 |
| Versioned manual notes | Done | scenario 18 |
| Longitudinal timeline and unit-checked trends | Done | scenario 7 |
| Dataset adapters with provenance | Done | scenario 10 |
| Research integrity (`exclude_synthetic`) | Done | scenario 17 |
| Multiformat extraction, quarantine, injection defense, factuality | Done | Part A tests, `test_factuality_pipeline.py` |

## Known Limitations (demo scope)
- Directory listing filters and paginates in Python; move to SQL for scale.
- Large files pending split: `clinical_workspace/service.py`, `PatientDetailPage.tsx`.
- Data loading uses `useEffect`; migrate to TanStack Query.
- Static demo adapter mirrors backend rules by hand and may drift.
