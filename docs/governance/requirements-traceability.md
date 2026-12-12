# 02 — Requirement Traceability Matrix (RTM)

**Project:** `Enterprise-SkillOps-AI-Pipeline`
**Purpose:** Map every functional, non-functional, data, and technical requirement to its architecture artifact, verification method, and implementation status.
**Status legend:** `I` = implemented & verified; `O` = open enterprise policy decision (design complete; requires organizational HR/legal sign-off).

> **Verification snapshot (2026-12-13):** The cross-platform Docker + Python implementation satisfies all engineering requirements below, backed by **35 passing automated tests** and deterministic exported snapshots in `examples/verified_outputs/`. Only enterprise HR/legal policy parameters (retention/deletion specifics and consent copy, `AMB-08`) remain open for organizational confirmation.

---

## 1. Business Requirements

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| BR-01 | Support onboarding, promotion, and work-stack/PoC transitions | `01` §2, §4; `03`; `07` §2 | Three live plans + UI/API journeys | I |
| BR-02 | Onboarding uses resume, interview feedback, JD, Week-1 notes | `01` §4.1; `04` §3; `11` Case 1 | `EMP-1001` fixture & tests | I |
| BR-03 | Promotion uses target JD, competency matrix, appraisals, projects, 360 | `01` §4.2; `04` §3; `11` Case 2 | `EMP-2045` fixture & tests | I |
| BR-04 | PoC uses current/target stack, brief, hard deadlines; avoid delivery delays | `01` §4.3; `04` §3; `11` Case 3 | `EMP-3077` fixture + escalation test | I |
| BR-05 | Generate personalised training plan for every track | `07` §3–4 | Generated plans for cases 1–3 | I |
| BR-06 | Define objective post-training evaluation criteria and reviewer sign-off | `07` §6 | Active rubric + reviewer on every module | I |
| BR-07 | Automatically recalculate timelines on schedule/capacity changes | `07` §5 | `6 -> 1.5 h/week` recalculation tests (all 3 cases) | I |
| BR-08 | Recommendations & timelines accurate, fair, auditable, free of skew/leakage | `05`, `06`, `08` | Quality, parity, leakage, fairness & audit tests | I |
| BR-09 | AI recommends/drafts; humans approve; never auto-approve promotions or fail probation | `01` §5; `05` §5 | HITL approval workflow & audit logs | I |
| BR-10 | Modular, governed end-to-end pipeline | `03`; `08`; `10` | Clean service boundaries + stage orchestration | I |
| BR-11 | Support batch, on-demand, and event-driven execution | `01` §6; `03` §5 | `run_batch.py`, REST API, event outbox | I |
| BR-12 | Realistic synthetic dataset covering 3 transitions + malformed case | `11`; `synthetic.py` | 11 employees, 43 docs, 12 quarantined defects | I |

---

## 2. Pillar 1 — CONOPS & Problem Framing

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T1-01 | CONOPS across all three employee transitions | `01` §4 | Architecture & UI verification | I |
| T1-02 | Personas: employee, manager, L&D partner, SME assessor, HR, auditor, steward | `01` §3; `config/roles.yaml` | 8-role RBAC enforcement | I |
| T1-03 | Human–AI interaction posture (HITL control points) | `01` §5 | Approval gates on plans & timelines | I |
| T1-04 | Operational constraints | `01` §7 | Config policies & architecture review | I |
| T1-05 | Explicit must-not-do boundaries | `01` §8 | Automated guardrails & tests | I |
| T1-06 | Map structured and unstructured data sources | `01` §9; `04` §2–3 | 4 source categories ingested | I |
| T1-07 | Measurable business metrics | `01` §10.1 | Dashboard & OLAP facts | I |
| T1-08 | Measurable ML/AI metrics | `01` §10.2 | Parity, rubric coverage & drift metrics | I |
| T1-09 | NFR metrics (relevance, clarity, latency, skill lift, fairness, auditability) | `01` §10.3 | Observability endpoints & run logs | I |

---

## 3. Pillar 2 — Data Ingestion & 5-Layer Storage

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T2-01 | Ingestion flows for all four data categories | `04` §2–3 | `ingestion/seed.py`, `ingestion/synthetic.py` | I |
| T2-02 | Employee/role profiles (resumes, JDs, interview, appraisal, 360, Week-1, PoC briefs) | `04` §3.1; `11` | Silver tables populated & verified | I |
| T2-03 | Learning/rubric catalogues (modules, prerequisites, evaluation templates) | `04` §3.2; `11` | 21 active modules, 22 rubrics, 86 criteria | I |
| T2-04 | Schedule/workload signals (leave/shift, calendar, sprint/release/PoC milestones) | `04` §3.3; `11` | Availability & milestone ingestion | I |
| T2-05 | Ad-hoc documents (transcripts, KT docs, meeting notes, briefs) | `04` §3.4; `11` | Redacted ChromaDB vector index | I |
| T2-06 | Multi-layer storage: Bronze, Silver, OLAP, Vector/Document, OLTP | `04` §4; `03` §4 | `src/skillops/storage/*` | I |
| T2-07 | Parse & reconcile Week-1 notes / PoC briefs against formal JDs with provenance | `04` §6 | Bronze raw JSON + SHA-256 + reconciliation rules | I |
| T2-08 | Ingestion error handling, retries, and structured audit logs | `04` §7; `08` §4 | Outbox retry, DB lock retry, stage `run_logs` | I |

---

## 4. Pillar 3 — Data Quality Gates, Privacy & Governance

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T3-01 | Automated validation before feature pipeline | `05` §2 | `quality/gates.py`, `quality/service.py` | I |
| T3-02 | Schema validation (`G1`) | `05` G1 | `SCHEMA_INVALID` quarantine tests | I |
| T3-03 | Missing mandatory fields (`G4`) | `05` G4 | `config/quality_rules.yaml` + Case 4 | I |
| T3-04 | Outdated JD/rubric versions (`G3`) | `05` G3 | `OUTDATED_VERSION` quarantine test | I |
| T3-05 | Sharp conflicts in feedback (`G5`) | `05` G5 | `FEEDBACK_CONFLICT` quarantine test (4 records) | I |
| T3-06 | Missing schedule feed fallback (`G4/G8`) | `05` §3.2 | `EMP-4099` configured capacity fallback | I |
| T3-07 | PII/sensitive detection and masking (`G6`) | `05` §4 | `test_quarantine_preview_masks_pii` + `test_mask_email` | I |
| T3-08 | Quarantine isolation (no corruption of Silver/plans/metrics) | `05` §3 | `test_quarantined_records_do_not_reach_silver` | I |
| T3-09 | Privacy, RBAC, and India DPDP Act alignment | `05` §5–6 | `governance/rbac.py` + DPDP control map | I |
| T3-10 | Restrict interview notes, committee inputs, and calendar details by role | `05` §5.2 | `tests/unit/test_rbac.py` & API 403 checks | I |

---

## 5. Pillar 4 — Feature Engineering & Unified Feature Store

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T4-01 | Shared transformation logic across all three tracks | `06` §3 | Single path in `features/compute.py` | I |
| T4-02 | Fitment & gap features (JD match, interview/appraisal, Week-1 delta, stack delta, urgency) | `06` §4.2 | 24 registered feature definitions | I |
| T4-03 | Schedule & capacity features (weekly hours, high-load windows, prerequisite depth) | `06` §4.3 | `tests/unit/test_features.py` | I |
| T4-04 | Prevent training-serving skew | `06` §5 | `test_offline_online_parity` (`0/11` failures) | I |
| T4-05 | Prevent data leakage (future outcomes, post-training scores) | `06` §6 | `test_plan_outcomes_do_not_leak_into_features` | I |
| T4-06 | Prevent fairness bias (rotational shifts, approved leave) | `06` §7 | `test_leave_changes_capacity_not_capability` + fairness report | I |
| T4-07 | Unified feature store/registry with offline (DuckDB/Parquet) and online (SQLite) retrieval | `06` §2, §8 | `features/store.py` | I |

---

## 6. Pillar 5 — Plan, Evaluation & Dynamic Schedule Engine

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T5-01 | Deterministic, explainable decision & retrieval logic | `07` §3 | `planning/engine.py` | I |
| T5-02 | Ordered, prerequisite-aware plans for all three tracks | `07` §4 | NetworkX topological sort + `test_plan_prerequisites_and_rubrics` | I |
| T5-03 | Post-training evaluation criteria per module (task, rubric threshold, reviewer) | `07` §6 | 100% rubric coverage + `test_rubric_scoring_thresholds` | I |
| T5-04 | Event-driven schedule recalculation (`ScheduleChanged`) | `07` §5 | Idempotent outbox in `schedule/engine.py` | I |
| T5-05 | Preserve completed modules and prerequisites during rescheduling | `07` §5 | Invariant checks in `test_scheduler.py` | I |
| T5-06 | Versioned timeline diffs + hard-deadline escalation | `07` §5.5–5.6 | Verified across all 3 cases in `examples/verified_outputs/` | I |

---

## 7. Pillar 6 — Versioning, Orchestration & Observability

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| T6-01 | Version datasets, feature definitions, rules, plans, and timelines | `08` §2 | `versioning/registry.py` + live Git SHA manifest | I |
| T6-02 | Reproducibility and non-destructive plan snapshot rollback | `08` §2.4–2.5 | `test_plan_rollback_restores_prior_snapshot` | I |
| T6-03 | Automated E2E workflow orchestration with stage-level logging & retries | `08` §3 | `orchestration/pipeline.py` + `pipeline_execution_log.json` | I |
| T6-04 | Data/concept/schedule drift monitoring (PSI) & continual-learning triggers | `08` §5 | `observability/drift.py` + `test_drift_detects_distribution_change` | I |

---

## 8. Non-Functional, Data & Technical Requirements

| ID | Requirement | Design Artifact | Verification | Status |
|---|---|---|---|---|
| NFR-01 | Schedule-update & plan-generation low latency | `01` §7.1 | Stage logs (`< 1 s` end-to-end locally) | I |
| NFR-02 | Append-only auditability of high-impact decisions | `05` §7; `08` §4 | `audit.py` + `GET /audit/events` | I |
| NFR-03 | Privacy/PII minimization & RBAC enforcement | `05` §4–5 | `test_quality.py`, `test_rbac.py` | I |
| NFR-04 | 100% quarantine isolation | `05` §3 | `test_quarantined_records_do_not_reach_silver` | I |
| NFR-05 | Offline operation without paid external APIs | `09` §6 | Deterministic core + local hashing embeddings | I |
| NFR-06 | Cross-platform portability (Windows / Linux / macOS) | `09` §7; `Dockerfile` | Docker Compose + 35/35 Pytest pass in `python:3.11-slim` | I |
| DR-01 | Source provenance, version/effective dates & point-in-time semantics | `04` §6; `06` §2.3 | Bronze provenance + as-of feature queries | I |
| DR-02 | Enterprise DPDP retention & consent legal approval | `05` §6.4; `14` | Documented control map awaiting legal sign-off | O (`AMB-08`) |

---

## 9. Coverage Summary

- **Implemented & Verified (`I`):** All engineering, data-pipeline, feature-store, planning, scheduling, governance, versioning, observability, and cross-platform Docker requirements (verified via **35 passing Pytest checks** and `examples/verified_outputs/`).
- **Open Organizational Policy Items (`O`):** Enterprise DPDP retention schedules and legal consent wording (`AMB-08`), documented for HR/legal sign-off prior to production rollout.
