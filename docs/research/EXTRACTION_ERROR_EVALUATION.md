# Extraction Error Evaluation & Error Origin Analysis

> **Research Title:** Hallucination Detection and Factuality Verification of AI-Generated Longitudinal Cardiology Patient Summaries
> **Module:** `backend/app/verification/` (`factuality_verifier.py`, `metrics.py`, `service.py`)

---

## 1. Three Separate Evaluation Layers

1. **Layer A — Document Extraction Quality:** Evaluates raw parser/OCR fidelity using Character Error Rate (`compute_cer`), Word Error Rate (`compute_wer`), numerical exact-match, unit/date accuracy, and table cell fidelity. Handwriting is tracked separately via `DocumentPage.has_handwriting`.
2. **Layer B — Summary Factuality & Hallucination Detection:** Evaluates atomic `SummaryClaim` predictions against independent raw source evidence across H1–H8 taxonomy (`accuracy`, `hallucination_precision`, `hallucination_recall`, `hallucination_f1`, `false_positive_rate`, `false_negative_rate`, confusion matrix, error-type recall, and critical omission rate).
3. **Layer C — Physician Verification Agreement:** Tracks independent clinician assessments vs AI verifier outputs (`compute_cohens_kappa` observed agreement & Cohen's $\kappa$).

---

## 2. Error Origin Tracing (14 Supported Origins)

`trace_error_origin()` inspects Layer 1 (Original Source) $\rightarrow$ Layer 2 (Extracted Fact) $\rightarrow$ Layer 3 (Summary Claim):

- Original `45%` $\rightarrow$ OCR `65%` $\rightarrow$ Summary `65%` $\implies$ `OCR_ERROR` (propagation of extraction defect; final summary still flagged inconsistent with source).
- Original `45%` $\rightarrow$ Extracted `45%` $\rightarrow$ Summary `65%` $\implies$ `SUMMARY_GENERATION_ERROR` (generator hallucination).
- Original `45%` $\rightarrow$ Extracted `55%` $\rightarrow$ Summary `65%` $\implies$ Multi-origin (`OCR_ERROR` / `CLINICAL_ENTITY_EXTRACTION_ERROR` + `SUMMARY_GENERATION_ERROR`).

All 14 `ErrorOrigin` codes are defined in `backend/app/clinical_intelligence/constants.py`.
