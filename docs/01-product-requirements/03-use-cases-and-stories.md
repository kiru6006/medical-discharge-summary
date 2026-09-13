# Clinical Use Cases & User Stories (with Acceptance Criteria)

> **Document ID:** DOC-03-UCS  
> **Status:** FINALIZED — v2.5

---

## 1. Clinical Use Cases (UC-01 to UC-14)

### UC-01: Inpatient Discharge Summary Generation
* **Actor:** Attending Cardiologist
* **Flow:** Doctor selects an inpatient encounter with 5 uploaded documents (Admission Note, 2 Lab Reports, Echo, Cath Lab Report). Doctor triggers "Extract All" $\to$ Reviews extracted cards in the Extraction Review Modal $\to$ Clicks "Accept All" $\to$ Triggers "Generate Discharge Summary" $\to$ Summary generates in $< 15$ seconds with evidence citations and priority cards.

### UC-02: Outpatient Consultation with External Records
* **Actor:** OPD Cardiologist
* **Flow:** Patient arrives with old reports from Apollo Hospital and a current physical exam sheet. Doctor selects "Outpatient Consultation" $\to$ System detects "Apollo Hospital" as external source $\to$ Doctor confirms findings $\to$ Generates a 10-section Outpatient Consultation Summary linking past cardiac history to current examination vitals.

### UC-03: Multi-Document Batch Upload & Confirmation Gate
* **Actor:** Medical Records Officer / Nurse
* **Flow:** User selects 4 PDF/image files $\to$ System shows pre-upload confirmation popup with file sizes and page counts $\to$ User deselects 1 blurry file and confirms $\to$ System ingests remaining 3 files simultaneously.

### UC-04: Deterministic Lab Range & OCR Decimal Repair
* **Actor:** Automated Pipeline (Node 3.5)
* **Flow:** OCR extracts Serum Creatinine as `12` due to missed decimal point $\to$ Node 3.5 identifies that `12 mg/dL` exceeds normal bounds for non-dialysis patient $\to$ Compares against typical OCR typo patterns and repairs to `1.2 mg/dL` with a high-confidence diagnostic log.

### UC-05: Category Auto-Mapping & Completeness Tracking
* **Actor:** Attending Cardiologist
* **Flow:** Doctor views "Category Completeness Dashboard" $\to$ Sees that `Key Imaging (Echo)` and `Lab Summary` are 100% complete, but `Medications` is 0% $\to$ Doctor uploads missing prescription $\to$ Completeness jumps to 100%.

### UC-06: Critical Cardiology Alert & LVEF Detection
* **Actor:** Automated Quality Node (Node 9)
* **Flow:** Echo report contains `LVEF: 28%` $\to$ System highlights `High Priority: Severe LV Systolic Dysfunction (LVEF <= 35%)` in the Red Alert Banner and automatically checks for GDMT (Guideline-Directed Medical Therapy: ACEi/ARNI, Beta-blocker, MRA, SGLT2i).

### UC-07: Inline Summary Editing & Audit Trail
* **Actor:** Attending Cardiologist
* **Flow:** Doctor clicks "Edit" on the Hospital Course section $\to$ Modifies postoperative recovery details $\to$ Clicks "Save" $\to$ System computes inline visual diff and appends change to immutable audit trail.

### UC-08: Electronic Approval & Summary Signing
* **Actor:** Authorized Cardiologist
* **Flow:** Doctor reviews all priority cards $\to$ Clicks "Sign & Approve Discharge Summary" $\to$ Status transitions from `draft` to `approved` $\to$ Summary is locked against unauthenticated modifications.

---

## 2. Gherkin User Stories & Acceptance Criteria

```gherkin
Feature: Doctor Confirmation Gate for Extracted Data

  Scenario: Doctor accepts extracted lab data for summary inclusion
    Given a patient document "CBC_Report.pdf" has been processed with extraction_status "extracted"
    When the doctor opens the "Extraction Review Modal"
    And clicks "Accept Extraction"
    Then the system updates acceptance_status to "accepted"
    And updates the Category Completeness score for "Lab Summary"
    And enables the data to feed into the Summary Generation prompt

  Scenario: Unaccepted data is excluded from summary generation
    Given a patient document has extraction_status "extracted" but acceptance_status "pending"
    When the doctor generates a summary
    Then the system ignores the pending document data
    And displays a warning: "1 document with pending review was excluded"
```

```gherkin
Feature: Hospital Source Detection

  Scenario: Identifying external hospital reports
    Given a patient brings a PDF report with header "Max Super Speciality Hospital, Saket"
    When the document is ingested
    Then the system sets source_hospital_name to "Max Super Speciality Hospital"
    And sets is_external to true
    And displays a blue "Max Super Speciality Hospital (External)" badge on the document card
```
