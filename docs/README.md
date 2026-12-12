# Enterprise-SkillOps-AI-Pipeline — Architecture & Engineering Documentation

> **Status:** Complete architecture package and working cross-platform Docker/local implementation (`skillops`). Verified outcomes, automated test evidence (`39 passed`), and exported snapshots live in [operations/verification-report.md](operations/verification-report.md) and `examples/verified_outputs/`.

---

## 1. Executive Summary

`Enterprise-SkillOps-AI-Pipeline` is a modular, governed, locally runnable data and feature pipeline for an enterprise Learning & Development (L&D) competency platform supporting three employee transitions:

1. **New-Hire Onboarding** — resume, interview positives/gaps, official JD, and Week-1 undocumented expectations.
2. **Internal Promotion / Role Growth** — target JD, competency matrix, appraisals, project history, and 360/mentor feedback.
3. **Work-Stack / PoC Shift** — current versus target stack, temporary project/PoC brief, and hard delivery deadlines.

A fourth synthetic **malformed** case proves that automated quality gates isolate bad records in a masked quarantine store instead of letting them corrupt Silver tables, plans, or metrics.

The architecture separates **Bronze raw landing**, **Silver conformed data**, **OLAP analytics**, a **vector/document store**, and an **OLTP operational store**, with a unified **feature store/registry** and a **versioned plan + dynamic schedule engine**. It runs in **batch**, **on-demand**, and **event-driven** modes, enforces **human-in-the-loop (HITL)** approval, and aligns privacy/RBAC controls with India's **DPDP Act**.

---

## 2. Documentation Index

### Architecture (`docs/architecture/`)
| Document | Scope |
|---|---|
| [CONOPS, Personas & Metrics](architecture/conops-and-metrics.md) | Three transition journeys, personas, HITL controls, run modes, constraints, must-not-do boundaries, KPIs |
| [System Architecture](architecture/system-architecture.md) | Context/container views, 5-layer storage responsibilities, interfaces, ADRs, deployment & failure modes |
| [Data Ingestion & Storage](architecture/ingestion-and-storage.md) | Four source categories, Bronze/Silver/OLAP/Vector/OLTP, unstructured reconciliation, provenance |
| [Data Quality, Privacy & DPDP](architecture/quality-privacy-dpdp.md) | Automated gates G0–G10, quarantine lifecycle, PII masking, RBAC matrix, India DPDP controls, audit trail |
| [Feature Store, Skew, Leakage & Fairness](architecture/feature-store-and-fairness.md) | 24-feature catalogue, offline/online parity, leakage guards, capacity-only leave/shift fairness |
| [Plan, Evaluation & Schedule Engine](architecture/planning-and-scheduling.md) | Prerequisite-ordered plans, rubrics, event-driven recalculation (`6 -> 1.5 h/week` diffs), escalation |
| [Versioning, Orchestration & Observability](architecture/versioning-and-observability.md) | Immutable manifests, plan snapshot rollback, 8-stage DAG orchestration, run logs, PSI drift monitoring |
| [Technology Stack & Trade-Offs](architecture/technology-stack.md) | Tool rationale, alternatives, cost/licensing, offline compliance, production scale-out path |
| [Synthetic Dataset Schema](architecture/dataset-schema.md) | Canonical entity schemas, four synthetic case bundles, malformed defect catalog |

### Governance (`docs/governance/`)
| Document | Scope |
|---|---|
| [Requirements Traceability Matrix](governance/requirements-traceability.md) | End-to-end traceability from business, data, and NFR requirements to implementation & tests |
| [Open Governance Decisions & Assumptions](governance/open-decisions.md) | Engineering defaults vs. organizational HR/legal policy items requiring production sign-off |

### Operations (`docs/operations/`)
| Document | Scope |
|---|---|
| [Directory Structure & Packaging Hygiene](operations/directory-structure.md) | Clean `src/skillops/` package hierarchy, stage mapping, and gitignore hygiene |
| [Delivery Roadmap & Risk Register](operations/delivery-roadmap.md) | Completed engineering phases, dependency graph, and operational risk register |
| [Verification Report](operations/verification-report.md) | Verified outcomes, 39-test Pytest evidence, deliberate trade-offs, and reproduction steps |
| [Interactive 5-Minute Walkthrough](operations/interactive-walkthrough.md) | Guided UI & Swagger API walkthrough across all platform screens and RBAC roles |

---

## 3. How to Run & Verify

1. Review [operations/verification-report.md](operations/verification-report.md) for verified metrics and test results (`39 passed`).
2. Launch with Docker (`docker compose up --build`) or native Python (see root `README.md`).
3. Follow [operations/interactive-walkthrough.md](operations/interactive-walkthrough.md) for the interactive walkthrough.
