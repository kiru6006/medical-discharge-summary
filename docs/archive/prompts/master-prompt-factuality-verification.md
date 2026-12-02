# CLAUDE CODE MASTER IMPLEMENTATION PROMPT

## PROJECT: AI-Generated Longitudinal Cardiology Summary Hallucination Detection & Factuality Verification

You are acting as a **Senior AI Architect + Principal AI/ML Engineer + Senior Full-Stack Engineer + Research Engineer**.

The existing application is already substantially implemented based on the project specifications in `/docs/`.

Your task is **NOT to rebuild the application**.

Your task is to:

1. Inspect the existing codebase.
2. Understand the current architecture and implementation.
3. Preserve working functionality.
4. Identify architectural gaps against this updated research objective.
5. Add a research-grade **AI-generated clinical summary hallucination detection and factuality verification layer**.
6. Refactor existing components only where required.
7. Maintain backward compatibility wherever practical.
8. Implement incrementally with tests after every major change.
9. Do not introduce unnecessary infrastructure or over-engineering.

---

# 1. IMPORTANT RESEARCH DIRECTION

The research focus has changed.

The project is **NOT primarily about generating cardiology summaries**.

The existing summary generator is now treated as the **source system under evaluation**.

The primary research problem is:

> AI-generated longitudinal cardiology patient summaries may contain unsupported, incorrect, contradictory, fabricated, or temporally inconsistent clinical claims. The research investigates whether an evidence-grounded claim-level verification framework can detect these errors accurately and improve factual reliability and traceability.

Therefore:

### GENERATION = INPUT

### VERIFICATION = RESEARCH CORE

The system must generate an AI summary using the existing pipeline and then independently evaluate the generated summary.

Do NOT allow the verification system to simply trust the structured data that was used to generate the summary.

The verifier must independently trace claims back to the underlying source evidence.

---

# 2. RESEARCH TITLE

Use the working research title:

> Hallucination Detection and Factuality Verification of AI-Generated Longitudinal Cardiology Patient Summaries

Do not rename the project without explicit instruction.

---

# 3. CURRENT SYSTEM

The existing system contains:

- React 18
- TypeScript
- Vite
- Tailwind
- shadcn/ui
- Zustand
- TanStack Query
- TanStack Table
- FastAPI
- Python
- Pydantic v2
- SQLAlchemy 2
- SQLite for local development
- PostgreSQL compatibility
- LangGraph
- Anthropic SDK
- Gemini SDK
- Ollama fallback
- PyMuPDF
- pdfplumber
- Pillow
- Tesseract
- clinical extraction agents
- document classification
- lab validation
- medication reconciliation
- timeline synthesis
- summary generation
- evidence linking
- doctor confirmation gate
- hospital provenance
- audit trail
- category mapping
- quality/alert checking

Read all existing `/docs/` specifications before making architectural decisions.

At minimum inspect:

- `/docs/ARCHITECTURE.md`
- `/docs/TECH_STACK.md`
- `/docs/DATA_MODELS.md`
- `/docs/API_SPEC.md`
- `/docs/AGENT_SPEC.md`
- `/docs/UI_SPEC.md`
- `/docs/PROJECT_PLAN.md`

Also inspect:

- existing backend agents
- LangGraph workflows
- database models
- migrations
- existing tests
- frontend summary components
- evidence components
- audit components
- existing datasets
- configuration files
- environment configuration

---

# 4. FIRST TASK: DO NOT CODE

Before modifying anything, perform a repository audit.

Produce:

`docs/RESEARCH_ARCHITECTURE_GAP_ANALYSIS.md`

Include:

## Existing functionality

What already exists.

## Research-relevant functionality

Which existing components can be reused.

## Missing functionality

Identify what is required for:

- claim extraction
- evidence retrieval
- claim verification
- hallucination classification
- temporal verification
- contradiction detection
- omission detection
- factuality metrics
- experiment management
- baseline comparison
- gold-standard evaluation
- research reporting

## Architectural risks

Explicitly identify:

- circular verification
- verifier seeing generated structured data instead of source evidence
- generator/verifier using the same assumptions
- evidence leakage
- evaluation leakage
- benchmark contamination
- hallucination masking
- false positives
- false negatives
- over-reliance on LLM-as-judge
- deterministic matcher limitations
- temporal reasoning errors

## Recommended changes

Separate changes into:

- MUST HAVE
- SHOULD HAVE
- OPTIONAL

Do not implement OPTIONAL items without approval.

After producing the gap analysis, stop and report findings.

Do not start large-scale coding until the architecture is understood.

---

# 5. NEW TARGET ARCHITECTURE

The target research architecture is:

```text
                 SOURCE PATIENT RECORDS
                         |
                         v
              Existing Document Pipeline
                         |
                         v
              Existing Clinical Extraction
                         |
                         v
              Existing Summary Generator
                         |
                         v
              AI-GENERATED SUMMARY
                         |
                         |
                 RESEARCH VERIFICATION
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
   Claim Extraction   Temporal       Claim Type
      Engine          Parsing        Classification
          |              |              |
          +--------------+--------------+
                         |
                         v
                Evidence Retrieval
                         |
                         v
                Evidence Alignment
                         |
                         v
              Claim Verification Engine
                         |
        +----------------+----------------+
        |                |                |
        v                v                v
    SUPPORTED       UNSUPPORTED       CONTRADICTED
        |                |                |
        +----------------+----------------+
                         |
                         v
                 Temporal Validation
                         |
                         v
                 Clinical Criticality
                         |
                         v
              Hallucination Classification
                         |
                         v
                Verification Score
                         |
                         v
             Doctor / Research Review
                         |
                         v
                Experiment Dataset
                         |
                         v
                 Evaluation Metrics
```

---

# 6. CRITICAL ARCHITECTURAL PRINCIPLE

The verifier must not validate the generated summary against only the structured data that was created by the same generation pipeline.

That creates circular validation.

Instead:

```text
Generated Claim
      |
      v
Retrieve Evidence
      |
      v
Original Source Document
      |
      v
Relevant Source Text / Table / Page
      |
      v
Independent Verification
```

The underlying source record is the authoritative evidence layer.

---

# 7. NEW RESEARCH MODULE

Create:

```text
backend/app/verification/
```

Recommended structure:

```text
backend/app/verification/
├── __init__.py
├── schemas.py
├── models.py
├── repository.py
├── service.py
├── claim_extractor.py
├── claim_classifier.py
├── evidence_retriever.py
├── evidence_aligner.py
├── factuality_verifier.py
├── temporal_verifier.py
├── contradiction_detector.py
├── omission_detector.py
├── hallucination_classifier.py
├── critical_fact_detector.py
├── scoring.py
├── experiment_runner.py
├── baseline_runner.py
└── metrics/
    ├── factuality.py
    ├── hallucination.py
    ├── evidence.py
    ├── temporal.py
    └── completeness.py
```

Prompts:

```text
backend/app/verification/prompts/
├── extract_claims.py
├── verify_claim.py
├── classify_error.py
├── temporal_verification.py
└── critical_fact_evaluation.py
```

Tests:

```text
backend/tests/verification/
├── test_claim_extraction.py
├── test_evidence_retrieval.py
├── test_claim_verification.py
├── test_temporal_verification.py
├── test_contradiction_detection.py
├── test_hallucination_classification.py
├── test_metrics.py
└── test_baseline_comparison.py
```

---

# 8. CLAIM-LEVEL DATA MODEL

Add a research-grade claim model.

Recommended entity:

`SummaryClaim`

Fields should include approximately:

```text
id
summary_id
claim_text
claim_type
section
patient_id
encounter_id

source_status
verification_status
error_type

confidence
criticality

created_at
verified_at
verifier_version
```

Claim types should include:

```text
DEMOGRAPHIC
DIAGNOSIS
SYMPTOM
MEDICATION
PROCEDURE
LAB_RESULT
ECHOCARDIOGRAM
ECG
CATHETERIZATION
VITAL
COMORBIDITY
TEMPORAL_EVENT
CLINICAL_STATUS
OTHER
```

Verification status:

```text
SUPPORTED
PARTIALLY_SUPPORTED
UNSUPPORTED
CONTRADICTED
TEMPORALLY_INCONSISTENT
UNVERIFIABLE
```

Do not collapse all errors into HALLUCINATION.

---

# 9. HALLUCINATION TAXONOMY

Implement an explicit taxonomy.

## H1 — Unsupported Claim

The claim cannot be located or supported by the source records.

Example:

Summary:

> Patient underwent CABG in 2022.

Source records:

No evidence of CABG.

Classification:

```text
UNSUPPORTED
```

---

## H2 — Contradictory Claim

The generated claim conflicts with the source record.

Example:

Source:

```text
LVEF = 42%
```

Generated:

```text
LVEF = 55%
```

Classification:

```text
CONTRADICTED
```

---

## H3 — Numerical Hallucination

Generated numerical value differs from the authoritative source.

Examples:

```text
LDL 138 → generated as 118
LVEF 42 → generated as 52
HbA1c 8.1 → generated as 7.1
```

---

## H4 — Medication Hallucination

Generated medication information does not match source evidence.

Examples:

- drug not present
- wrong dose
- wrong frequency
- incorrectly marked discontinued
- incorrectly marked active

---

## H5 — Temporal Hallucination

Generated statement has incorrect chronology.

Example:

```text
PCI 2024
Echo 2025
```

Generated:

> PCI was performed after the 2025 echo.

Classification:

```text
TEMPORALLY_INCONSISTENT
```

---

## H6 — Entity Hallucination

Incorrect:

- patient
- hospital
- doctor
- procedure
- vessel
- diagnosis
- medication

---

## H7 — Composite Claim Error

A sentence contains multiple facts and only some are supported.

Example:

> Patient has CAD, underwent PCI in 2024 and currently has LVEF 42%.

Possible result:

```text
CAD = SUPPORTED
PCI = SUPPORTED
LVEF = CONTRADICTED
```

The system must support claim decomposition.

---

## H8 — Clinically Significant Hallucination

An error involving clinically important information.

Examples:

- medication
- allergy
- LVEF
- troponin
- renal function
- major diagnosis
- procedure
- stent
- anticoagulation

Criticality:

```text
CRITICAL
HIGH
MEDIUM
LOW
```

Do not use this as a clinical decision engine.

It is an evaluation classification.

---

# 10. CLAIM EXTRACTION

Create a Claim Extraction Node.

Input:

```text
AI-generated summary
```

Output:

```json
{
  "claims": [
    {
      "claim_id": "C001",
      "claim_text": "LVEF was 42% on the latest echocardiogram.",
      "claim_type": "ECHOCARDIOGRAM",
      "section": "Diagnostic Findings"
    }
  ]
}
```

Important:

The claim extractor should not determine whether the statement is true.

It only extracts claims.

This separation is mandatory.

---

# 11. EVIDENCE RETRIEVAL

For every claim:

```text
Claim
 ↓
Search source documents
 ↓
Retrieve relevant passages
 ↓
Retrieve page/document metadata
 ↓
Return evidence candidates
```

Evidence object:

```json
{
  "document_id": "DOC-001",
  "page_number": 3,
  "source_text": "LVEF is approximately 42%.",
  "match_type": "EXACT",
  "retrieval_score": 0.97
}
```

Support:

- exact numerical matches
- normalized text matching
- semantic retrieval
- temporal proximity
- document metadata
- structured source spans

Do not rely solely on embeddings.

For numerical clinical facts, deterministic matching must have priority.

---

# 12. EVIDENCE HIERARCHY

Implement a configurable evidence hierarchy.

Suggested order:

```text
1. Original clinical document text
2. Original document table
3. OCR text with confidence
4. Structured extracted clinical fact
5. Doctor-confirmed extracted fact
6. Derived deterministic value
7. LLM interpretation
```

The verifier should prioritize higher-level evidence.

The generated summary must NEVER become its own evidence source.

---

# 13. CLAIM VERIFICATION

Implement:

```text
verify_claim()
```

Input:

```text
Generated Claim
+
Evidence Candidates
+
Temporal Context
```

Output:

```json
{
  "status": "SUPPORTED",
  "confidence": 0.96,
  "reason": "...",
  "evidence_ids": ["EV001"]
}
```

Possible statuses:

```text
SUPPORTED
PARTIALLY_SUPPORTED
UNSUPPORTED
CONTRADICTED
TEMPORALLY_INCONSISTENT
UNVERIFIABLE
```

---

# 14. HYBRID VERIFICATION STRATEGY

Do NOT make this entirely LLM-based.

Use a hybrid verifier.

## Level 1: Deterministic verification

Use code for:

- numbers
- dates
- medication names
- doses
- units
- exact entities
- source-page matching
- structured values
- temporal ordering

## Level 2: Semantic verification

Use embeddings/NLP for:

- paraphrases
- synonymous expressions
- semantic similarity
- clinical phrase alignment

## Level 3: LLM reasoning

Use an LLM only when:

- claim meaning is ambiguous
- evidence contains paraphrases
- contradiction requires reasoning
- temporal interpretation is complex
- composite claim needs decomposition

The LLM must receive:

```text
CLAIM
+
EVIDENCE
```

It must NOT receive unrestricted patient context when unnecessary.

---

# 15. IMPORTANT: DO NOT USE "ZERO HALLUCINATION"

The existing system uses the phrase:

> ZERO HALLUCINATION

Retain it only as an engineering aspiration.

For the research system, replace the conceptual assumption with:

> HALLUCINATION DETECTION AND FACTUALITY VERIFICATION

Never claim that the generator is mathematically guaranteed to produce zero hallucinations.

The research exists precisely because hallucinations cannot be assumed absent.

---

# 16. TEMPORAL VERIFICATION ENGINE

Create an explicit temporal reasoning layer.

Represent events:

```text
event
event_date
event_type
source_document
source_page
```

Examples:

```text
PCI → 2024-04-12
Echo → 2025-08-10
Echo → 2026-02-15
Medication change → 2026-02-16
```

Verify generated statements such as:

```text
latest
previous
before
after
since
subsequently
historically
currently
recently
```

The system must detect:

```text
incorrect ordering
wrong "latest" value
wrong historical/current distinction
incorrect change direction
```

---

# 17. LONGITUDINAL CHANGE VERIFICATION

This is important to the research.

For generated claims such as:

> LVEF declined from 55% to 42%.

The verifier must identify:

```text
Previous evidence:
LVEF = 55%
Date = 2025-01-10

Latest evidence:
LVEF = 42%
Date = 2026-02-15
```

Then independently calculate:

```text
change = 42 - 55
       = -13 percentage points
```

The verifier must determine whether the generated statement is supported.

Do not trust the generator's interpretation.

---

# 18. CRITICAL FACT SET

Create a configurable critical-fact registry.

Examples:

```text
LVEF
Troponin
Creatinine
Potassium
HbA1c
LDL
Major diagnosis
PCI
CABG
Stent
Anticoagulant
Antiplatelet
Beta blocker
Allergy
Major procedure
```

The registry should be configurable.

Do not hard-code all medical knowledge into Python.

---

# 19. OMISSION DETECTION

Treat omission separately from hallucination.

A summary may be factually correct but omit an important fact.

Example:

Source:

```text
LVEF 42%
```

Summary:

> Patient has coronary artery disease.

This may be:

```text
FACTUALLY_SUPPORTED
BUT_CRITICAL_FACT_OMITTED
```

Create:

`critical_fact_detector.py`

The research system should distinguish:

```text
Hallucination
Omission
Contradiction
Unsupported claim
Correct claim
```

This distinction is essential for meaningful evaluation.

---

# 20. BASELINE SYSTEM

Create a baseline verification approach.

The baseline should be deliberately simpler.

Example:

```text
AI Summary
   ↓
Conventional LLM Judge
   ↓
Supported / Unsupported
```

No specialized:

- evidence retrieval
- temporal engine
- deterministic numerical verification
- claim-level decomposition

The baseline provides the comparison condition.

---

# 21. PROPOSED SYSTEM

Proposed system:

```text
AI Summary
   ↓
Claim Extraction
   ↓
Claim Classification
   ↓
Evidence Retrieval
   ↓
Deterministic Verification
   ↓
Semantic Verification
   ↓
Temporal Verification
   ↓
LLM Verification where required
   ↓
Hallucination Classification
   ↓
Evidence Traceability
```

This is the research system.

---

# 22. EXPERIMENTAL DESIGN

Create an experiment framework.

Each experiment must have:

```text
experiment_id
dataset_version
generator_model
generator_version
verifier_version
baseline_version
prompt_version
timestamp
configuration
results
```

Do not mix experiment results.

Every experiment must be reproducible.

---

# 23. DATASET DESIGN

Create:

```text
data/research/
├── raw/
├── generated/
├── claims/
├── annotations/
├── gold_standard/
└── experiments/
```

Create a gold-standard annotation format.

Example:

```json
{
  "claim_id": "C001",
  "gold_status": "CONTRADICTED",
  "gold_error_type": "NUMERICAL_HALLUCINATION",
  "criticality": "HIGH",
  "evidence_document": "DOC-004",
  "evidence_page": 2
}
```

Synthetic data may be used for development.

Research evaluation must clearly distinguish:

```text
development data
validation data
test data
```

Do not evaluate on the same records used to construct the rules.

---

# 24. CONTROLLED HALLUCINATION TEST SET

Create a controlled evaluation dataset containing deliberately injected errors.

This is important because naturally occurring hallucinations may be insufficient for a reliable MSc experiment.

Create controlled perturbations such as:

### Numerical

```text
42 → 52
138 → 118
8.1 → 6.1
```

### Temporal

```text
2024 → 2025
latest → previous
before → after
```

### Medication

```text
Atorvastatin → Rosuvastatin
10 mg → 20 mg
continued → discontinued
```

### Diagnosis

```text
CAD → no CAD
```

### Procedure

```text
PCI → CABG
```

### Unsupported addition

Add a clinical fact absent from the record.

### Composite claim

Change one component of a multi-fact statement.

Store the perturbation metadata separately.

The production verifier must not know that a test claim was deliberately injected.

---

# 25. EVALUATION METRICS

Implement:

## Claim verification

```text
Accuracy
Precision
Recall
F1
```

## Hallucination detection

```text
Hallucination Precision
Hallucination Recall
Hallucination F1
False Positive Rate
False Negative Rate
```

## Error category detection

Measure separately for:

```text
Numerical
Medication
Temporal
Diagnosis
Procedure
Entity
Unsupported
Contradiction
```

## Evidence

```text
Evidence Coverage
Evidence Precision
Evidence Recall
Traceability Rate
```

## Critical information

```text
Critical Fact Recall
Critical Fact Precision
Critical Omission Rate
```

## Overall

Create:

```text
Unsupported Claim Rate
Contradiction Rate
Factual Error Rate
Critical Error Rate
```

Do not invent a single "AI safety score" unless scientifically justified.

---

# 26. AVOID SIMPLE ROUGE/BLEU DEPENDENCY

Do not use ROUGE or BLEU as primary factuality metrics.

They may be reported as secondary text similarity metrics if useful.

Primary evaluation must focus on:

```text
claim correctness
evidence support
hallucination detection
contradiction detection
temporal correctness
critical fact recall
```

---

# 27. STATISTICAL ANALYSIS

The experiment runner should support:

- confusion matrix
- precision
- recall
- F1
- confidence intervals where appropriate
- baseline vs proposed comparison

If the dataset size supports statistical testing, implement an appropriate paired statistical comparison.

Do not automatically choose a statistical test without checking assumptions.

Record:

```text
sample size
test used
effect size
confidence interval
p-value
```

Do not manufacture statistical significance.

---

# 28. DOCTOR REVIEW

Maintain human-in-the-loop validation.

Create a UI where the reviewer sees:

```text
Generated Claim

Verification Status

Evidence

Source Document

Page

Error Type

Criticality

Verifier Confidence
```

Example:

```text
CLAIM
"LVEF improved from 42% to 55%."

STATUS
CONTRADICTED

SOURCE EVIDENCE
2026 Echo
LVEF = 42%

VERIFICATION
The generated claim reverses the documented longitudinal change.

ERROR TYPE
TEMPORAL / NUMERICAL

CRITICALITY
HIGH
```

Do not allow the system to silently correct the summary.

Flag it.

---

# 29. VERIFICATION UI

Add a dedicated:

```text
Factuality Verification
```

view.

Recommended sections:

```text
Verification Overview
Claim Analysis
Hallucination Findings
Critical Errors
Evidence Coverage
Temporal Consistency
Omissions
Source Evidence
Experiment Metrics
```

Summary banner:

```text
Claims: 42
Supported: 35
Unsupported: 3
Contradicted: 2
Temporal Errors: 1
Unverifiable: 1
Critical Errors: 1
```

Do not represent this as a medical safety guarantee.

---

# 30. SUMMARY DISPLAY

The generated summary should show verification state.

Example:

```text
LVEF is 42%.        [SUPPORTED]

LDL is 138 mg/dL.   [SUPPORTED]

Patient underwent CABG in 2024. [UNSUPPORTED]

LVEF improved from 42% to 55%. [CONTRADICTED]
```

Clicking the verification status should open the evidence.

---

# 31. API DESIGN

Add APIs approximately like:

```text
POST /api/v1/summaries/{summary_id}/verify

GET /api/v1/summaries/{summary_id}/verification

GET /api/v1/summaries/{summary_id}/claims

GET /api/v1/claims/{claim_id}

GET /api/v1/claims/{claim_id}/evidence

POST /api/v1/claims/{claim_id}/review

GET /api/v1/experiments

POST /api/v1/experiments

GET /api/v1/experiments/{experiment_id}

GET /api/v1/experiments/{experiment_id}/metrics

GET /api/v1/experiments/{experiment_id}/comparison
```

Follow existing API conventions.

Do not duplicate existing endpoints.

---

# 32. RESEARCH AUDIT TRAIL

Every verification must record:

```text
summary version
claim version
source documents
source pages
retrieval method
verification method
model
model version
prompt version
verifier version
timestamp
human decision
```

This is necessary for reproducibility.

---

# 33. MODEL VERSIONING

Never store only:

```text
model = claude
```

Store:

```text
provider
model
model_version
prompt_version
temperature
max_tokens
verification_version
```

The same applies to the summary generator.

---

# 34. PROMPT VERSIONING

Every research prompt must have:

```text
prompt_id
version
created_at
```

Example:

```text
CLAIM_EXTRACTOR_V1
CLAIM_VERIFIER_V1
TEMPORAL_VERIFIER_V1
HALLUCINATION_CLASSIFIER_V1
```

Never silently change prompts used in experiments.

---

# 35. RESEARCH REPRODUCIBILITY

Create:

```text
docs/RESEARCH_PROTOCOL.md
docs/HALLUCINATION_TAXONOMY.md
docs/VERIFICATION_METHODOLOGY.md
docs/EVALUATION_PROTOCOL.md
docs/DATASET_PROTOCOL.md
docs/EXPERIMENT_PROTOCOL.md
```

These documents must describe:

- research design
- baseline
- proposed architecture
- datasets
- claim taxonomy
- annotation process
- metrics
- experiment configuration
- limitations
- threats to validity

---

# 36. IMPORTANT RESEARCH SEPARATION

Maintain these three concepts separately:

```text
GENERATION
VERIFICATION
EVALUATION
```

### Generation

Produces the summary.

### Verification

Determines whether individual generated claims are supported.

### Evaluation

Measures how well the verification system performs against gold-standard labels.

Do not mix them.

---

# 37. DO NOT CREATE CIRCULAR VALIDATION

Bad architecture:

```text
LLM Summary
   ↓
LLM Verifier
   ↓
same structured facts used to create summary
   ↓
SUPPORTED
```

Preferred:

```text
Original Documents
       |
       +--------------------+
       |                    |
       v                    v
Summary Generator      Evidence Store
       |                    |
       v                    |
Generated Claims            |
       |                    |
       +---------> Verifier
                     |
                     v
                Verification
```

The source record is the ultimate evidence.

---

# 38. CLINICAL SAFETY BOUNDARY

The system is a research prototype.

It must NOT:

- diagnose
- prescribe
- recommend treatment
- automatically change medications
- autonomously approve clinical summaries
- claim clinical safety
- claim zero hallucination
- replace a cardiologist

The system only:

> detects and verifies factual consistency of generated information against source evidence.

---

# 39. LOCAL-FIRST REQUIREMENT

Preserve the local-first architecture.

Development should continue to support:

```text
localhost
SQLite
local filesystem
Ollama
```

Do not require:

- Kubernetes
- Redis
- Kafka
- Celery
- cloud databases
- cloud object storage

for the research MVP.

Cloud providers may remain optional adapters.

---

# 40. LLM ABSTRACTION

Do not hard-code verification to one provider.

Create/use an abstraction such as:

```text
LLMProvider
```

Supporting:

```text
Anthropic
Gemini
Ollama
```

Research experiments must record which model was used.

---

# 41. PERFORMANCE VS RESEARCH VALIDITY

Do not optimize prematurely.

For research:

```text
correctness > latency
reproducibility > convenience
traceability > response speed
```

Performance optimization can be performed after correctness is established.

---

# 42. TESTING REQUIREMENTS

Every new component requires tests.

Minimum:

### Unit tests

- claim extraction
- number comparison
- medication comparison
- date comparison
- evidence matching
- contradiction detection
- temporal validation
- scoring
- metrics

### Integration tests

```text
Summary
→ Claims
→ Evidence
→ Verification
→ Metrics
```

### Adversarial tests

Test:

- missing evidence
- conflicting documents
- OCR errors
- duplicate documents
- contradictory lab values
- multiple dates
- multiple medications
- same test on multiple dates
- historical vs current medication
- partial evidence

### Regression tests

Existing functionality must continue to pass.

---

# 43. QUALITY GATE

Before declaring implementation complete:

```text
Backend tests PASS
Frontend tests PASS
Type checks PASS
Lint PASS
Migration PASS
API tests PASS
Verification tests PASS
Existing functionality PASS
```

If something fails:

1. Diagnose.
2. Fix the smallest necessary component.
3. Re-run tests.
4. Document the change.

Do not bypass failing tests.

---

# 44. CODING RULES

Follow these rules strictly:

1. Inspect before modifying.
2. Reuse existing services where appropriate.
3. Do not duplicate models.
4. Do not create parallel architectures unnecessarily.
5. Follow existing naming conventions.
6. Keep functions small.
7. Use Pydantic models for API contracts.
8. Use SQLAlchemy models for persistence.
9. Add migrations for schema changes.
10. TypeScript must remain strongly typed.
11. Do not use `any` unless technically justified.
12. No secrets in source code.
13. No real patient data.
14. No fabricated clinical evidence.
15. No silent fallback from failed verification to "supported."
16. Unknown must remain UNKNOWN/UNVERIFIABLE.
17. Preserve auditability.
18. Every research result must be reproducible.

---

# 45. IMPLEMENTATION ORDER

Implement in this exact order.

## PHASE 0

Repository audit.

Deliver:

```text
docs/RESEARCH_ARCHITECTURE_GAP_ANALYSIS.md
```

STOP.

Wait for approval.

---

## PHASE 1

Data model.

Implement:

```text
SummaryClaim
ClaimEvidence
VerificationResult
Experiment
ExperimentResult
GoldStandardAnnotation
```

Add migration.

Tests.

STOP.

---

## PHASE 2

Claim extraction.

Implement:

```text
claim_extractor.py
```

Extract claims from existing generated summaries.

Tests.

STOP.

---

## PHASE 3

Evidence retrieval.

Implement:

```text
evidence_retriever.py
evidence_aligner.py
```

Use source documents.

Tests.

STOP.

---

## PHASE 4

Deterministic verification.

Implement:

```text
numerical verification
date verification
medication verification
entity verification
exact evidence matching
```

Tests.

STOP.

---

## PHASE 5

Semantic verification.

Add:

```text
embedding similarity
semantic evidence matching
LLM verification fallback
```

Tests.

STOP.

---

## PHASE 6

Temporal verification.

Implement:

```text
event chronology
latest/previous detection
change direction
historical/current distinction
```

Tests.

STOP.

---

## PHASE 7

Hallucination taxonomy.

Implement:

```text
unsupported
contradicted
numerical
medication
temporal
entity
composite
critical
```

Tests.

STOP.

---

## PHASE 8

Omission and critical-fact detection.

Implement:

```text
critical fact registry
critical omission detection
```

Tests.

STOP.

---

## PHASE 9

Baseline verifier.

Implement conventional LLM-based verification.

Record all experiment metadata.

Tests.

STOP.

---

## PHASE 10

Proposed verifier.

Implement complete evidence-grounded verification workflow.

Tests.

STOP.

---

## PHASE 11

Experiment framework.

Implement:

```text
dataset versioning
experiment execution
metrics
comparison
confusion matrix
result persistence
```

Tests.

STOP.

---

## PHASE 12

Research UI.

Implement:

```text
Factuality Verification
Claim Analysis
Evidence Viewer
Hallucination Findings
Experiment Dashboard
```

Tests.

STOP.

---

## PHASE 13

Controlled hallucination benchmark.

Create synthetic controlled-error test cases.

Ensure the verifier does not receive perturbation metadata.

Run experiments.

Generate results.

STOP.

---

## PHASE 14

Research documentation.

Update:

```text
RESEARCH_PROTOCOL.md
VERIFICATION_METHODOLOGY.md
EVALUATION_PROTOCOL.md
DATASET_PROTOCOL.md
HALLUCINATION_TAXONOMY.md
```

Generate architecture diagrams where appropriate.

---

# 46. EXPECTED FINAL RESEARCH PIPELINE

The final system should demonstrate:

```text
              ORIGINAL RECORDS
                     |
                     |
             EXISTING AI SYSTEM
                     |
                     v
              GENERATED SUMMARY
                     |
                     v
              CLAIM EXTRACTION
                     |
                     v
              CLAIM CLASSIFICATION
                     |
                     v
              EVIDENCE RETRIEVAL
                     |
                     v
          +----------+----------+
          |                     |
          v                     v
   Deterministic          Semantic/LLM
    Verification           Verification
          |                     |
          +----------+----------+
                     |
                     v
             TEMPORAL CHECK
                     |
                     v
          HALLUCINATION CLASSIFIER
                     |
                     v
            CRITICAL FACT CHECK
                     |
                     v
              FINAL RESULT
                     |
          +----------+----------+
          |          |          |
          v          v          v
      SUPPORTED  HALLUCINATED  OMITTED
          |          |          |
          +----------+----------+
                     |
                     v
              SOURCE EVIDENCE
                     |
                     v
               HUMAN REVIEW
                     |
                     v
               EXPERIMENT DATA
                     |
                     v
              METRICS / RESULTS
```

---

# 47. FINAL ACCEPTANCE CRITERIA

The implementation is successful only if the system can answer:

### Claim 1

> What did the AI-generated summary claim?

### Claim 2

> Is that claim supported by the original patient record?

### Claim 3

> Where is the supporting evidence?

### Claim 4

> If unsupported, what type of hallucination is it?

### Claim 5

> If contradicted, what does the source record actually say?

### Claim 6

> Is the generated temporal relationship correct?

### Claim 7

> Was an important clinical fact omitted?

### Claim 8

> How accurately does the proposed verifier detect these errors compared with the baseline?

### Claim 9

> Can another researcher reproduce the experiment?

If the system cannot answer these questions, the research implementation is incomplete.

---

# 48. MOST IMPORTANT INSTRUCTION

Do not optimize this project for producing a prettier clinical summary.

Optimize the research system for:

```text
FACTUALITY
EVIDENCE
TRACEABILITY
HALLUCINATION DETECTION
TEMPORAL CONSISTENCY
REPRODUCIBILITY
MEASURABLE EVALUATION
```

The existing summary generator is the **object being evaluated**.

The new verification architecture is the **research contribution**.

Do not let the project drift back into becoming primarily a clinical summarization application.

---

# 49. EXECUTION PROTOCOL

For every phase:

```text
1. Inspect existing implementation.
2. Identify affected files.
3. Explain proposed changes.
4. Implement smallest coherent change.
5. Run tests.
6. Fix failures.
7. Update documentation.
8. Report:
   - files changed
   - functionality added
   - tests executed
   - test results
   - architectural decisions
   - known limitations
9. STOP.
```

Never perform multiple major phases silently.

Never rewrite the entire project.

Never delete working functionality without explicit justification.

Never claim an implementation is complete without running the relevant tests.

Begin with **PHASE 0 repository audit only**.