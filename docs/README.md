# Enterprise-SkillOps-AI-Pipeline — Architecture & Engineering Documentation

> **Status:** Complete architecture package and working cross-platform Docker/local implementation. Verified outcomes, test evidence (`35 passed`), and exported snapshots are in `15-implementation-report.md` and `artifacts/sample_outputs/`.

---

## 1. Executive Summary

`Enterprise-SkillOps-AI-Pipeline` is a modular, governed, locally runnable data and feature pipeline for an enterprise Learning & Development (L&D) competency platform supporting three employee transitions:

1. **New-Hire Onboarding** — resume, interview positives/gaps, official JD, and Week-1 undocumented expectations.
2. **Internal Promotion / Role Growth** — target JD, competency matrix, appraisals, project history, and 360/mentor feedback.
3. **Work-Stack / PoC Shift** — current versus target stack, temporary project/PoC brief, and hard delivery deadlines.

A fourth synthetic **malformed** case proves that automated quality gates isolate bad records in a masked quarantine store instead of letting them corrupt Silver tables, plans, or metrics.

The architecture separates **Bronze raw landing**, **Silver conformed data**, **OLAP analytics**, a **vector/document store**, and an **OLTP operational store**, with a unified **feature store/registry** and a **versioned plan + dynamic schedule engine**. It runs in **batch**, **on-demand**, and **event-driven** modes, enforces **human-in-the-loop (HITL)** approval, and aligns privacy/RBAC controls with India's **DPDP Act**.

The stack is 100% open-source, offline-capable, and containerized: **Python 3.11+, FastAPI, Streamlit, Pandas, Pydantic, SQLite, DuckDB, ChromaDB, NetworkX, Pytest, and Docker Compose**.

---

## 2. Document Map

| # | Document | Purpose | Platform Pillar |
|---|---|---|---|
| 01 | [CONOPS, personas & metrics](01-conops-personas-and-metrics.md) | Journeys, personas, HITL, run modes, constraints, must-not-do boundaries, KPIs | Pillar 1 |
| 02 | [Requirement traceability matrix](02-requirements-traceability-matrix.md) | Every functional, data, and NFR requirement mapped to design & verification | All |
| 03 | [System architecture](03-system-architecture.md) | Context/container views, 5 layers, interfaces, ADRs, deployment, failure modes | Pillars 1–6 |
| 04 | [Data ingestion & storage](04-data-ingestion-and-storage.md) | 4 source categories, Bronze/Silver/OLAP/Vector/OLTP, provenance, parsing | Pillar 2 |
| 05 | [Data quality, privacy & governance](05-data-quality-privacy-governance.md) | Quality gates G0–G10, quarantine, PII masking, RBAC, DPDP controls, audit | Pillar 3 |
| 06 | [Feature store, skew, leakage & fairness](06-feature-store-skew-leakage-fairness.md) | 24-feature catalogue, offline/online parity, leakage guards, fairness controls | Pillar 4 |
| 07 | [Plan, evaluation & schedule engine](07-plan-evaluation-schedule-engine.md) | Prerequisite-aware plans, rubrics, event-driven recalculation, 6→1.5 h/week diff | Pillar 5 |
| 08 | [Versioning, orchestration & observability](08-versioning-orchestration-observability.md) | Artifact versions, rollback, DAG orchestration, run logs, PSI drift monitoring | Pillar 6 |
| 09 | [Technology stack & justification](09-technology-stack.md) | Tool rationale, alternatives, trade-offs, cost/licensing, scale-out path | All |
| 10 | [Project directory structure](10-project-directory-structure.md) | Repository layout, stage organization, and packaging hygiene | All |
| 11 | [Synthetic dataset schema](11-synthetic-dataset-schema.md) | Entity schemas, four synthetic case bundles, malformed variants, volumes | Data |
| 12 | [Delivery roadmap & demo blueprint](12-implementation-roadmap.md) | Phased delivery plan, milestones, risk register, and walkthrough plan | All |
| 14 | [Ambiguities & open governance decisions](14-ambiguities-and-open-questions.md) | Design assumptions and enterprise HR/legal policy items requiring sign-off | Governance |
| 15 | [Implementation & verification report](15-implementation-report.md) | Built scope, verified numbers, test evidence, deviations, and limitations | Verification |

---

## 3. Platform Pillar Coverage

| Pillar | Capability | Primary Documentation |
|---|---|---|
| 1. CONOPS & Problem Framing | Three journeys, personas, HITL, run modes, constraints, must-not-do, KPIs | `01`, `02`, `03` |
| 2. Ingestion & 5-Layer Storage | Four source categories, five storage layers, parsing/reconciliation, provenance | `04`, `03`, `11` |
| 3. Quality Gates & Privacy | Automated validation, quarantine/fallback, PII masking, RBAC, DPDP controls | `05`, `02`, `11` |
| 4. Feature Engineering & Store | Shared cross-track features, offline/online parity, leakage & fairness safeguards | `06`, `02` |
| 5. Plan, Evaluation & Schedule | Prerequisite-aware plans, rubrics, event-driven recalculation, versioned diffs | `07`, `02` |
| 6. Versioning, Orchestration & Drift | Immutable manifests, rollback, automated E2E pipeline, run logs, PSI drift | `08`, `02` |

---

## 4. Key Architecture Decisions at a Glance

| ID | Decision | Rationale |
|---|---|---|
| DD-01 | Modular monolith + Docker Compose | Fast local runtime, zero cloud ops, cross-platform Windows/Linux/macOS parity, service-ready boundaries |
| DD-02 | Embedded storage: SQLite WAL + DuckDB + ChromaDB + Parquet/JSON | Zero-ops, free, reproducible, cleanly separated 5-layer data platform |
| DD-03 | Deterministic rules/scoring core; retrieval-assisted drafting | Works 100% offline without paid APIs; explainable and testable |
| DD-04 | Optional local LLM/embeddings behind adapter interfaces | Adds language capability without vendor lock-in; deterministic fallback |
| DD-05 | Event outbox + poller | Reliable, idempotent event-driven scheduling on SQLite; clean upgrade path to Kafka/SQS |
| DD-06 | HITL approval at plan, promotion, probation, and hard-deadline changes | Enforces human accountability and prevents automated promotion/probation decisions |
| DD-07 | Point-in-time feature joins + single transformation code path | Prevents training-serving skew and future-outcome leakage by construction |
| DD-08 | Immutable versions for datasets, features, rules, plans, and timelines | Full reproducibility, non-destructive rollback, and auditability |
| DD-09 | Field-level RBAC + PII redaction before indexing/logging | DPDP-aligned minimization and purpose limitation |
| DD-10 | Capacity-aware scheduling with prerequisite DAG and versioned diff | Preserves completed work and prerequisites during capacity drops (`6 -> 1.5 h/week`) |

---

## 5. How to Run & Verify

1. Review `15-implementation-report.md` for verified metrics, test results (`35 passed`), and deliberate trade-offs.
2. Launch via Docker (`docker compose up --build`) or native Python (see root `README.md`).
3. Follow `demo/demo_script.md` for the 5-minute end-to-end interactive walkthrough.
