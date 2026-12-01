# Patient 360° Clinical Workspace Specification

## 1. Persistent Clinical Header
Displays verified patient identity (`Name`, `MRN`, `Age/Sex`, `Blood Group`), explicit `data_source` provenance badge (`MANUAL_ENTRY`, `PUBLIC_DATASET`, `SYNTHETIC`), documented allergies (`Not documented` when absent), active encounter switcher across all OPD/IPD episodes, `Converted from OPD #id` link when applicable, Ward/Room/Bed or OPD Visit Type, and multidisciplinary care team actions.

## 2. 31 Grouped Clinical Categories
Desktop left sticky sidebar and mobile `<select>` navigator organize patient records into 6 clinical groups across **31 categories**:
1. **Workspace:** `1. Overview`
2. **Presentation & History:** `2. Demographics & Administrative`, `3. Chief Complaints`, `4. History of Present Illness`, `5. Past Medical History`, `6. Past Surgical & Cardiac History`, `7. Family & Social History`, `8. Allergies & Adverse Reactions`
3. **Diagnostics & Labs:** `9. Vital Signs & Anthropometrics`, `10. Physical Examination`, `11. Laboratory Investigations`, `12. ECG Findings`, `13. Echocardiography`, `14. Radiology & Cardiac Imaging`, `15. Coronary Angiography & Cath Lab`
4. **Cardiology & Interventions:** `16. Diagnoses & Clinical Impressions`, `17. Procedures & Interventions`, `18. Hospital Course & Clinical Progress`, `19. Daily Multidisciplinary Assessment`, `20. Complications & Critical Events`
5. **Medications & Multidisciplinary:** `21. Medications & Reconciliation`, `22. Nursing Observations`, `23. Diet & Nutrition`, `24. Physiotherapy & Cardiac Rehab`, `25. Specialist Consultations`
6. **Discharge & AI Verification:** `26. Discharge Instructions & Follow-Up`, `27. Red-Flag Symptoms & Patient Advice`, `28. Clinical Documents & Raw OCR`, `29. Longitudinal Timeline & Trends`, `30. AI Summary & Factuality Verification`, `31. Physician Review & Audit Trail`

## 3. Summary View vs Detailed View & Anti-Fabrication Rules
- Every category provides a **Summary View** and **Detailed View** toggle.
- Empty categories strictly render: `"No information documented for the selected encounter."`
- Measurements in `Overview` explicitly badge `"Current Enc"` vs `"Prior Enc #<id>"` with exact clinical date so historical values are never misrepresented as current.
- **Global In-Patient Search** searches exclusively within the authorized patient's encounters and labels AI-generated summaries with `[AI-GENERATED SUMMARY]`.
