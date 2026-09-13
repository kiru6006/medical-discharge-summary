# Non-Functional Requirements Specification (NFR)

> **Document ID:** DOC-04-NFR  
> **Status:** FINALIZED — v2.5

---

## 1. Performance & Latency SLAs

| Pipeline Step | Target Latency (p50) | Max Allowed Latency (p95) | Optimization Technique |
| :--- | :--- | :--- | :--- |
| **Document Upload & Storage** | $< 500\text{ ms}$ | $< 2.0\text{ s}$ | Async streaming to local file storage. |
| **OCR & Text Extraction** | $< 1.5\text{ s}$ / page | $< 4.0\text{ s}$ / page | Dual-engine `pdfplumber` + `PyMuPDF` with thread pool. |
| **Document Classification (Node 2)** | $< 1.0\text{ s}$ | $< 2.5\text{ s}$ | Fast LLM (Gemini 1.5 Flash) with concise classification prompt. |
| **Clinical Entity Extraction (Node 3)** | $< 3.5\text{ s}$ | $< 8.0\text{ s}$ | Type-specific structured schema prompts. |
| **Deterministic Lab Validation (Node 3.5)** | $< 50\text{ ms}$ | $< 150\text{ ms}$ | **0-Token** in-memory lookup table. |
| **Summary Generation (Node 7)** | $< 8.0\text{ s}$ | $< 15.0\text{ s}$ | Claude 3.5 Sonnet structured synthesis. |
| **Full Inpatient Pipeline (5 docs)** | $< 25.0\text{ s}$ | $< 45.0\text{ s}$ | Parallelized document pre-extraction. |

---

## 2. Clinical Accuracy & Zero-Hallucination Guarantees

1. **Grounding Benchmark Score:** Must maintain $\ge 95\%$ accuracy on the benchmark suite (current score: **$96.7\%$**).
2. **Zero Inferred Diagnoses:** If a medical finding (e.g. Troponin-T level) is absent from the input documents, the agent must output `Not Documented` and must **never** extrapolate or fabricate a value.
3. **Biochemical Bounds Enforcement:** All numerical lab outputs are validated against the physiological sanity dictionary (`lab_reference.py`) to catch decimal misreads or OCR artifacts.

---

## 3. Security, Privacy & Compliance (HIPAA / NABH / DISHA)

1. **Local-First Data Storage:** All patient databases (`data/cardio.db`) and document binaries (`data/documents/`) remain inside the hospital's private network perimeter.
2. **Deterministic PII Redaction:** Patient names, phone numbers, Aadhaar, and national IDs are replaced with synthetic tokens (`[PATIENT_NAME_1]`) in Node 1 before any text is sent to cloud LLMs, and re-hydrated locally in Node 10.
3. **Immutable Audit Logging:** All create, update, review, and delete actions are permanently appended to `audit_logs` with timestamps, actor IDs, and JSON state diffs.
4. **Air-Gapped Deployment Ready:** If hospital policy prohibits cloud API egress, the system switches seamlessly to local **Ollama (`llama3:8b` / `llama3.1:8b`)** with zero external network traffic.
