# Immutable Audit Trail & Regulatory Compliance Specification

> **Document ID:** DOC-04-AUD  
> **Status:** FINALIZED — v2.5

---

## 1. Compliance Mandates (NABH / DISHA / HIPAA)

Under medical negligence law and hospital accreditation standards (NABH in India, HIPAA in the US), any clinical summary authored with AI assistance must provide:
1. **Clear Attribution:** Delineation between AI-generated text and doctor-authored edits.
2. **Immutable Version History:** Inability to silently alter medical records after doctor sign-off.
3. **Audit Log Record:** Granular logging of who accessed, extracted, accepted, modified, or exported patient summaries.

---

## 2. Audit Log Data Structure

Every action in the system creates an immutable record in the `audit_logs` database table:

```json
{
  "id": "aud-1289-4982",
  "patient_mrn": "MRN-2026-9842",
  "encounter_id": "enc-9021",
  "action_type": "summary_section_edited",
  "actor_id": "dr_sharma_cardio",
  "actor_role": "attending_cardiologist",
  "timestamp": "2026-09-12T11:45:00Z",
  "section_name": "hospital_course",
  "previous_value": "Patient underwent uneventful stent to LAD.",
  "new_value": "Patient underwent successful primary PCI with 3.0 x 24mm DES to proximal LAD with TIMI III flow.",
  "diff_summary": "Added stent dimensions and TIMI flow details.",
  "ip_address": "192.168.1.104"
}
```

---

## 3. Visual Diff Engine

The frontend includes an interactive **Audit Diff Viewer** (`AuditPage.tsx`) that renders red/green line-by-line diffs of all doctor modifications against the original AI generation, allowing clinical directors to review documentation fidelity at any time.
