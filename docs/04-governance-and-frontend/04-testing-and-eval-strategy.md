# Testing, Quality Assurance & LLM Evaluation Strategy

> **Document ID:** DOC-04-TST  
> **Status:** FINALIZED — v2.5

---

## 1. Test Architecture Overview

The testing strategy covers **Unit Testing**, **Integration Testing**, **Schema Contract Validation**, and **LLM Grounding Benchmark Evaluation**:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        TESTING PYRAMID                                 │
│                                                                        │
│                 [LLM Grounding Benchmark] (96.7%)                      │
│                  - 30 Synthetic/Real Clinical Sets                     │
│                                                                        │
│               [API & Workflow Integration Tests]                       │
│                - 28 Pytest suites across all routers                   │
│                                                                        │
│             [Deterministic Rules & Node Unit Tests]                    │
│              - Lab Validator, Hospital Detector, PII                   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Automated Test Suites (28/28 Passing)

Run tests locally with:
```bash
cd backend
source .venv/bin/activate
pytest tests/ -v
```

### Key Test Suites:
- `tests/test_v2_4_api_endpoints.py`: Tests document reader verification gates, diagnostic endpoints, and table-aware lab parsing.
- `tests/test_v2_5_category_mapping.py`: Tests hospital source detection, doctor acceptance gate, and category completeness scoring.
- `tests/test_v2_1_features.py`: Tests outpatient consultation workflow, external record ingestion, and PII hydration.
- `tests/test_nodes.py`: Tests individual LangGraph nodes in isolation with mock state fixtures.

---

## 3. LLM Grounding Evaluation Benchmark

To measure and prevent LLM hallucinations, the system runs an automated evaluation pipeline scoring against ground-truth clinical records:

| Metric | Target | Actual Score (v2.5) | Pass/Fail |
| :--- | :--- | :--- | :---: |
| **Entity Extraction Recall** | $\ge 95.0\%$ | **97.8%** | ✅ PASS |
| **Entity Extraction Precision** | $\ge 95.0\%$ | **98.2%** | ✅ PASS |
| **Lab Value Numerical Exactness** | $100.0\%$ | **100.0%** | ✅ PASS |
| **Zero-Hallucination Rate** | $\ge 95.0\%$ | **96.7%** | ✅ PASS |
| **Evidence Citation Precision** | $\ge 90.0\%$ | **94.5%** | ✅ PASS |


---

## Clinical & HIS Test Evidence (v3.2)
- Scenario catalogue (37 scenarios + regressions, 74 tests total): [06-clinical-and-his-test-scenarios.md](06-clinical-and-his-test-scenarios.md)
- Capability and validation matrix: [07-implementation-status.md](07-implementation-status.md)
- Grounding evaluation report: [eval/eval_report.md](../../eval/eval_report.md)
