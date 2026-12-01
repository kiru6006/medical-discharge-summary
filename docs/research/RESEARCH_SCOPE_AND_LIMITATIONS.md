# Research Scope, Clinical Boundaries & Limitations

## 1. Primary Research Contribution
Evidence-grounded, claim-level factuality and temporal verification of AI-generated longitudinal cardiology patient summaries. Document ingestion and extraction are enabling infrastructure and tracked error-origin layers, not separate handwriting-recognition or medical-imaging-diagnosis research projects.

## 2. Clinical Safety Boundary
- Research prototype only — does **not** independently diagnose, prescribe, recommend treatment, or autonomously approve clinical summaries.
- Does **not** claim regulatory certification (HIPAA/NABH/DISHA) or mathematical "zero hallucination".
- All unreviewed exports carry explicit `DRAFT` warnings.

## 3. Dataset & Evaluation Controls
- Frozen source records and generated summaries are shared across Baseline (`_baseline_simple_verify`) and Proposed (`verify_claim_hybrid`) runs in `VerificationService.create_and_run_experiment()`.
- Synthetic fixtures (`MRN-SYN-*`, `MRN-VER-*`) are strictly labeled synthetic and never mixed with real clinical records (e.g., MIMIC-IV if later approved).
- Perturbation metadata on `GoldStandardAnnotation` is never passed to the verifier under evaluation.

## 4. Known Limitations
- Legacy binary `.doc`/`.xls` formats are intentionally excluded unless converted to OOXML `.docx`/`.xlsx`.
- Handwriting OCR relies on local `pytesseract` (no cloud Vision/HTR dependency); low-confidence handwritten regions are flagged `UNCERTAIN` for physician review rather than guessed.
- Chart extraction captures documented axis/trend metadata and flags unreadable scales as `UNCERTAIN` rather than digitizing raw pixel curves.
- Application-level RBAC/auth defaults to local single-clinician dev mode (`AUTH_ENABLED=False`); institutional deployment requires enabling hospital SSO/RBAC and legal/privacy sign-off.
