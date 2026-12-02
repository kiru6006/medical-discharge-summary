# Physician Dashboard & Authorized Patient Directory

## 1. Dashboard Counters (`GET /api/v1/physicians/me/dashboard`)
All counters are computed from the database, scoped to the authenticated clinician:
1. **My assigned patients** — distinct patients with an active care-team assignment (or org-wide for `access_all_org_patients`).
2. **Active IPD admissions** — inpatient encounters not `DISCHARGED`/`CANCELLED`.
3. **Today's OPD consultations** — authorized OPD encounters.
4. **Scheduled follow-ups** — encounters with a `follow_up_date`.
5. **Pending reviews** — `ClinicalFact` rows with `human_review_status = PENDING_REVIEW`.
6. **Unresolved discrepancies** — `ClinicalFact` rows with `is_conflicting = true`.

## 2. Directory (`GET /api/v1/physicians/me/patients`)
Query parameters: `search`, `scope`, `department`, `data_source`, `has_documents`, `page`, `page_size`.

Exact lowercase `scope` values:

| `scope` | Meaning |
|---|---|
| `all` | every authorized patient |
| `my` | patients whose `primary_physician_id` is the caller |
| `active_ipd` | latest encounter is IPD and not discharged/cancelled |
| `opd` | latest encounter is OPD |
| `discharged` | latest encounter is `DISCHARGED` |
| `followup` | has a follow-up date or follow-up encounter |
| `pending_review` | at least one fact awaiting physician review |

## 3. UI
- Table view and compact view toggle, provenance badge (`SYNTHETIC`, `PUBLIC_DATASET`, `MANUAL_ENTRY`), pagination.
- Quick actions: register OPD patient, direct IPD admission, pending reviews hub, dataset dry-run / import panel.
