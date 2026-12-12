# 12 — Delivery Roadmap, Architecture Blueprint & Walkthrough Plan

**Project:** `Enterprise-SkillOps-AI-Pipeline`
**Status:** Phases 0–5 implemented and verified (`35 passed` tests in Docker; see `operations/verification-report.md` and `examples/verified_outputs/`).
**Purpose:** Phased engineering delivery record, acceptance criteria, risk register, and interactive walkthrough blueprint.

---

## 1. Delivery Baseline

| Aspect | Value |
|---|---|
| Environment | Cross-platform Docker Compose (Windows / Linux / macOS) or Python 3.10–3.12 |
| Data | Deterministic synthetic fixtures (no real PII) |
| Network | Fully offline runtime after container build / package install |
| Out of Scope (Pilot) | Production OIDC/SSO, KMS encryption, real HRMS/LMS webhooks |

---

## 2. Completed Phase Plan

### Phase 0 — Setup & Synthetic Dataset
- Confirmed architecture boundaries, open governance assumptions (`docs/14`), and directory layout (`docs/10`).
- Generated deterministic synthetic fixtures covering Onboarding (`EMP-1001`), Promotion (`EMP-2045`), PoC Shift (`EMP-3077`), and malformed validation cases (`EMP-4099`).
- Seeded learning catalogue (21 active modules, acyclic prerequisite DAG, 22 rubrics, 86 criteria).

### Phase 1 — Ingestion, 5-Layer Storage & Quality Gates
- Built Bronze raw JSON landing with SHA-256 provenance and manifests.
- Implemented automated quality & privacy gates (`G0`–`G10`), masked quarantine store (`256 PASS / 12 QUARANTINE`), and non-critical fallbacks.
- Implemented all five storage layers: Bronze JSON, Silver SQLite, DuckDB OLAP + Parquet, ChromaDB vector index, and SQLite OLTP (WAL).
- Enforced 8-role field-level RBAC and PII masking in the service layer.

### Phase 2 — Unified Feature Store & Safeguards
- Registered 24 cross-track feature definitions computed via one shared point-in-time library (`features/compute.py`).
- Verified offline (DuckDB/Parquet) vs. online (SQLite) parity (`0/11` failures), leakage canary exclusion, capacity-only leave handling, and descriptive fairness reporting (`PASS`).

### Phase 3 — Plan, Evaluation & Dynamic Schedule Engine
- Built prerequisite-aware module selection & topological scheduling via NetworkX (`70h`, `62h`, `48h` plans).
- Attached active rubrics, pass thresholds, and reviewer roles to 100% of planned modules.
- Built idempotent event outbox, versioned timeline diffs (`6 -> 1.5 h/week` across all 3 cases), HITL approval/rejection, and Case 3 hard-deadline escalation.

### Phase 4 — Orchestration, Versioning, Observability & UI
- Automated 8-stage end-to-end orchestration with stage-level run logs and outbox retry handling.
- Implemented version manifests (dataset, rules, features, plans, timelines, live Git SHA), non-destructive plan snapshot rollback, and PSI drift monitoring.
- Built FastAPI OpenAPI service and multi-page Streamlit dashboard with role switcher.

### Phase 5 — Containerization, Verification & Exported Artifacts
- Added cross-platform `Dockerfile` (`python:3.11-slim`), `docker-compose.yml` (`seed`, `api`, `ui`, `tests`, `batch`, `reset`), and `.dockerignore`.
- Verified **35 / 35 Pytest checks** inside Docker and exported deterministic snapshots to `examples/verified_outputs/`.

---

## 3. Critical Path & Dependencies

```mermaid
flowchart LR
    P0["Phase 0: setup + data"] --> P1["Phase 1: ingestion + quality"]
    P1 --> P2["Phase 2: feature store"]
    P2 --> P3["Phase 3: plan + schedule"]
    P3 --> P4["Phase 4: orchestration + UI"]
    P4 --> P5["Phase 5: Docker + verification"]
    P1 --> P4
    P2 --> P3
```

---

## 4. Interactive Walkthrough Plan (5 Minutes)

| Time | Segment | What to Show |
|---:|---|---|
| 0:00–0:40 | Overview | Three employee tracks, HITL posture, 5 storage layers, KPIs (pass rate, 0 parity failures, pending approvals) |
| 0:40–1:35 | Quality Gates | Valid records pass into Silver; Case 4 (`EMP-4099`) & malformed variants quarantined with reason codes and masked PII |
| 1:35–2:25 | Feature Store | Offline/online parity (`PASS`), 24 unified features, access-controlled ChromaDB retrieval, leakage & leave bias guards |
| 2:25–3:15 | Plans & Rubrics | Onboarding (70h), Promotion (62h), PoC (48h) plans; prerequisite ordering; rubric evaluation submission |
| 3:15–4:15 | Dynamic Scheduling | `6 -> 1.5 h/week` timeline diff (completed modules & prerequisites preserved), L&D HITL approval (`v1 -> v2`), PoC hard-deadline escalation |
| 4:15–5:00 | Governance & Observability | Role switch (`employee` 403 vs `auditor`), version manifest (live Git SHA), fairness report, audit trail, stage logs, PSI drift |

Full step-by-step walkthrough: `docs/operations/interactive-walkthrough.md`.

---

## 5. Engineering Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Quality gates bypassed | Low | High | Mandatory gate service before Silver write + automated quarantine isolation tests |
| Offline/online feature skew | Low | High | Single shared compute path + automated parity check across all employees |
| Data leakage from outcomes | Low | High | Strict `as_of` joins + leakage canary unit test |
| Cross-OS DB lock contention | Medium | Medium | SQLite WAL + `synchronous=NORMAL`, DuckDB lock retry, Docker named volume |
| Hard-deadline silent slip | Low | High | Explicit infeasibility detection & 4-option HITL escalation |
| DPDP policy drift | Medium | High | Explicit HR/legal sign-off register (`docs/14`) & RBAC/masking defaults |
| Offline retrieval failure | Low | Medium | Deterministic local hashing embedder (zero external API/model dependency) |

---

## 6. Related Documents

- Traceability: `governance/requirements-traceability.md`
- Open governance decisions: `governance/open-decisions.md`
- Directory structure: `operations/directory-structure.md`
- Technology stack: `architecture/technology-stack.md`
- Implementation report: `operations/verification-report.md`
