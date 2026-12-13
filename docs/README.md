# Enterprise-SkillOps-AI-Pipeline — Architecture Documentation

`Enterprise-SkillOps-AI-Pipeline` is a modular, governed data and feature pipeline for an enterprise Learning & Development (L&D) competency platform supporting three employee transitions:

1. **New-Hire Onboarding** — resume, interview positives/gaps, official JD, and Week-1 undocumented expectations.
2. **Internal Promotion / Role Growth** — target JD, competency matrix, appraisals, project history, and 360/mentor feedback.
3. **Work-Stack / PoC Shift** — current versus target stack, temporary project/PoC brief, and hard delivery deadlines.

---

## Architecture Documentation (`docs/architecture/`)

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
