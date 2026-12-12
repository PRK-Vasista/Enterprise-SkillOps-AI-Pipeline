# Enterprise-SkillOps-AI-Pipeline

**Repository:** https://github.com/PRK-Vasista/Enterprise-SkillOps-AI-Pipeline

End-to-end AI data and feature pipeline for an **Enterprise Learning & Development (L&D) Competency, Onboarding & Career Progression Platform**. The system assesses employees across three real workplace transitions, identifies competency and stack gaps, generates prerequisite-aware learning plans, evaluates post-training rubrics, and dynamically recalculates timelines when work schedules or deadlines change.

Runs **100% locally and offline** across **Docker, Linux, macOS, and Windows** with zero paid APIs or external model downloads: **Python 3.11+, FastAPI, Streamlit, Pandas, Pydantic, SQLite (WAL), DuckDB, ChromaDB, NetworkX, Pytest, and Docker Compose**.

---

## Key Capabilities & Verified Outcomes

| Scenario | Track | Generated Plan | Progress | Initial End | Schedule Disruption (`6 -> 1.5 h/wk`) Outcome |
|---|---|---|---:|---|---|
| `EMP-1001` Aarav Sharma | New-Hire Onboarding | 70h, 8 modules | 20h done / 50h left | 2027-01-29 | Effective 2026-12-14 -> **2027-08-06** (`+189d`), `FEASIBLE` (2 completed modules frozen; pending HITL approval) |
| `EMP-2045` Meera Iyer | Internal Promotion | 62h, 7 modules | 44h done / 18h left | 2027-01-29 | Seeded `approved`; disruption effective 2027-01-04 -> **2027-03-26** (`+56d`), `FEASIBLE` (5 completed modules frozen) |
| `EMP-3077` Rohan Verma | Work-Stack / PoC Shift | 48h, 6 modules | 28h done / 20h left | 2026-12-25 | Effective 2026-12-07 -> **2027-03-12** (`+77d`), **`INFEASIBLE`** vs. hard deadline `2026-12-28` (`6.67 h/wk` required; 4 HITL escalation options) |

- **Automated Data Quality & Quarantine Gates:** **256 PASS / 12 QUARANTINE** (`95.52%` pass rate) across PII exposure, feedback conflicts, schema errors, outdated JD versions, low extraction confidence, and prerequisite cycles (`EMP-4099` and malformed fixtures). Quarantined records never enter Silver and remain isolated with masked previews and raw Bronze provenance.
- **Unified Feature Store & Safeguards:** **24 versioned features** computed through a single shared point-in-time transformation library (`0 / 11` offline/online parity failures), verified leakage canary (post-`as_of` outcomes never leak), capacity-only handling of leave/shifts, and descriptive fairness reporting (`PASS`).
- **Automated Test Suite:** **39 / 39 Pytest tests passing** inside a clean `python:3.11-slim` Docker container (including PII-redacting structured logging & API error-handling tests).

---

## Quick Start — Docker (Recommended, Windows / Linux / macOS)

Requires **Docker Desktop** (Windows/macOS) or **Docker Engine + Docker Compose** (Linux). Uses a Docker named volume for SQLite/DuckDB/ChromaDB to guarantee identical behavior and eliminate host filesystem lock issues across OSes.

```bash
git clone https://github.com/PRK-Vasista/Enterprise-SkillOps-AI-Pipeline.git
cd Enterprise-SkillOps-AI-Pipeline

# Build image, seed data once, and start FastAPI (:8000) + Streamlit UI (:8501)
docker compose up --build
```

Open:
- **Streamlit Dashboard:** `http://localhost:8501`
- **FastAPI OpenAPI / Swagger:** `http://localhost:8000/docs`
- **Health Endpoint:** `http://localhost:8000/health`

Additional Docker commands:

```bash
# Run the full 39-test Pytest suite (isolated from live runtime volume)
docker compose --profile test run --rm tests

# Run an on-demand batch feature/OLAP/drift refresh
docker compose --profile ops run --rm batch

# Reset demo runtime data cleanly to the initial seeded state
docker compose --profile ops run --rm reset

# Stop services (add -v to wipe the named runtime volume)
docker compose down
```

---

## Quick Start — Native Python (Linux / macOS / Windows)

Requires Python **3.10–3.12** (recommended `3.11`).

### Linux / macOS (bash)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
python scripts/seed_synthetic_data.py --force
python -m pytest -q
```

Start API & UI in two terminals:

```bash
# Terminal 1 — FastAPI
python -m uvicorn skillops.api.app:app --reload --port 8000

# Terminal 2 — Streamlit UI
streamlit run src/skillops/ui/app.py
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python scripts\seed_synthetic_data.py --force
python -m pytest -q
```

Start API & UI in two terminals:

```powershell
# Terminal 1 — FastAPI
python -m uvicorn skillops.api.app:app --reload --port 8000

# Terminal 2 — Streamlit UI
streamlit run src\skillops\ui\app.py
```

Open `http://localhost:8501`. The first UI/API startup also bootstraps the synthetic dataset automatically if runtime storage is empty.

---

## Run Modes

| Mode | Native Command | Docker Command | Description |
|---|---|---|---|
| **Batch** | `python scripts/run_batch.py` | `docker compose --profile ops run --rm batch` | Refreshes features, DuckDB OLAP, version manifests, and PSI drift from Silver |
| **On-Demand** | UI **Learning Plans** or `POST /plans/{plan_id}/...` | Same via `:8501` / `:8000` | Generates/approves plans, logs progress, scores rubrics, supports plan rollback |
| **Event-Driven** | UI **Scheduling** or `POST /schedules/events` | Same via `:8501` / `:8000` | Emits idempotent `ScheduleChanged` events, builds versioned timeline diffs, enforces HITL approval |
| **Export Snapshots** | `python scripts/export_sample_outputs.py` | `docker compose run --rm --no-deps -v "$PWD/examples:/app/examples" api python scripts/export_sample_outputs.py` | Exports verified JSON + Markdown snapshots under `examples/verified_outputs/` |
| **Reset** | `python scripts/seed_synthetic_data.py --force` | `docker compose --profile ops run --rm reset` | Clears runtime data, reseeds fixtures, and rebuilds plans/events/vector index |

---

## Architecture Overview

```text
Multi-Source Inputs (Employee Profiles, Learning Catalogues, Schedule Signals, Ad-hoc Docs)
  -> Bronze Raw JSON + SHA-256 Provenance
  -> Quality & Privacy Gates (G0-G10: Schema, Ref, Version, Conflicts, PII Masking, DAG Cycles)
        |-- FAIL -> Masked Quarantine Store (strictly isolated from Silver)
        '-- PASS -> Silver Conformed SQLite
                      |-- DuckDB OLAP (Star Schema) + Parquet Offline Feature Store
                      |-- ChromaDB Vector/Document Store (Deterministic Local Embeddings + RBAC Metadata)
                      '-- SQLite OLTP WAL (Online Features, Plans, Rubrics, Timelines, Outbox, Audit)
                            -> FastAPI REST API (:8000) & Streamlit Multi-Role UI (:8501)
```

Core architectural controls:
- **Five Storage Layers:** Bronze JSON, Silver SQLite, DuckDB OLAP + Parquet, ChromaDB vector store, SQLite OLTP (WAL).
- **Quality Quarantine & Fallbacks:** Malformed records are blocked from Silver while preserving raw Bronze provenance; non-critical schedule gaps fall back visibly.
- **Privacy, RBAC & DPDP Controls:** Regex PII detection/masking, 8-role field-level access matrix, append-only audit trail, and zero raw resume text in vectors.
- **Anti-Skew, Anti-Leakage & Fairness:** Shared point-in-time feature transform path, strict `as_of` joins, leakage canaries, and capacity-only leave/shift rules.
- **Prerequisite DAG & Dynamic Rescheduling:** NetworkX topological ordering, 100% active rubric coverage, idempotent outbox, versioned timeline diffs preserving completed modules, and explicit hard-deadline escalation.
- **Reproducibility & Drift Monitoring:** Immutable manifests (dataset, rules, features, plans, timelines, live Git SHA), non-destructive plan rollback, stage-level run logs, and PSI drift monitoring.

---

## REST API Highlights

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Runtime and storage status |
| `GET` | `/dashboard` | Counts, quality, parity, drift, and fairness summary |
| `GET` | `/employees` | RBAC-filtered employee list |
| `GET` | `/employees/{id}/features` | Online, offline, parity check, and feature catalogue |
| `GET` | `/plans` | RBAC-filtered learning plans |
| `GET` | `/plans/{plan_id}` | Plan modules, evaluations, and versioned timelines |
| `POST` | `/plans/{plan_id}/approve` | HITL plan approval |
| `POST` | `/plans/{plan_id}/progress` | Record module progress |
| `POST` | `/plans/{plan_id}/evaluate` | Submit rubric scores and reviewer sign-off |
| `POST` | `/plans/{plan_id}/rollback` | Restore a prior plan snapshot as a new version |
| `POST` | `/schedules/events` | Emit an idempotent `ScheduleChanged` event |
| `POST` | `/schedules/retry` | Retry failed outbox events |
| `GET` | `/timelines?approval_status=PENDING` | Pending schedule change proposals |
| `POST` | `/timelines/{id}/approve` | Apply a timeline proposal and bump plan version |
| `POST` | `/timelines/{id}/reject` | Reject a pending timeline proposal |
| `GET` | `/quality/summary` | Quality pass/quarantine totals and reason breakdown |
| `GET` | `/quality/quarantine` | RBAC-filtered masked quarantine records |
| `POST` | `/documents/search` | Access-controlled local vector document search |
| `GET` | `/governance/fairness` | Descriptive fairness report with small-cell suppression |
| `GET` | `/observability/drift` | Latest PSI drift metrics |
| `GET` | `/versions/manifest` | Dataset, rule, feature, plan, timeline & Git SHA manifest |
| `GET` | `/audit/events` | Masked or full append-only audit trail by role |

Actor headers (for API testing):

```text
X-Actor-Id: EMP-7001
X-Actor-Role: lnd_partner
```

Supported roles: `employee`, `manager`, `lnd_partner`, `sme`, `hr`, `auditor`, `data_steward`, `administrator`.

---

## Project Layout

```text
Enterprise-SkillOps-AI-Pipeline/
├── Dockerfile                  Cross-platform Python 3.11 container image
├── docker-compose.yml          Multi-service orchestration (seed, api, ui, tests, batch, reset)
├── config/                     Quality, RBAC, fairness, schedule, and drift YAML policies
├── docs/
│   ├── README.md               Documentation index
│   ├── architecture/           CONOPS, system architecture, 5-layer storage, DPDP, features, scheduling & stack
│   ├── governance/             Requirements traceability matrix & open governance decisions
│   └── operations/             Directory guide, delivery roadmap, verification report & walkthrough
├── examples/verified_outputs/  Verified exported JSON & Markdown snapshots (all 3 cases + logs)
├── scripts/                    Seed, batch, vector-index, sample export, and payload-size utilities
├── src/skillops/
│   ├── core/                   Settings, PII-safe logging, domain exceptions, SQLite DB, schema, models, DI container
│   ├── ingestion/              Synthetic dataset generator, seeder, access-controlled document indexer
│   ├── quality/                Quality gates G0-G10 and masked quarantine service
│   ├── storage/                Bronze JSON, Silver SQLite, DuckDB OLAP, ChromaDB vector, SQLite OLTP
│   ├── features/               24 feature definitions, shared compute, offline/online store, fairness
│   ├── planning/               NetworkX DAG selection, rubrics, plans & evaluations
│   ├── scheduling/             Idempotent event outbox, timeline diff engine & hard-deadline escalation
│   ├── governance/             Field-level RBAC, PII masking, and append-only audit service
│   ├── versioning/             Immutable dataset/rule/plan manifests & snapshot registry
│   ├── observability/          Dashboard metrics and PSI drift monitoring
│   ├── orchestration/          End-to-end 8-stage pipeline and stage run logs
│   ├── api/                    FastAPI REST API, correlation middleware & Pydantic schemas
│   └── ui/                     Streamlit multi-role interactive console
└── tests/                      39 unit and integration tests
```

## Documentation

Start with [docs/README.md](docs/README.md), then explore:
- [docs/architecture/conops-and-metrics.md](docs/architecture/conops-and-metrics.md) — CONOPS, personas, HITL controls, run modes, and KPIs.
- [docs/architecture/system-architecture.md](docs/architecture/system-architecture.md) — Context/container views, 5-layer storage, and ADRs.
- [docs/architecture/quality-privacy-dpdp.md](docs/architecture/quality-privacy-dpdp.md) — Quality gates, quarantine, PII masking, RBAC, and DPDP controls.
- [docs/architecture/feature-store-and-fairness.md](docs/architecture/feature-store-and-fairness.md) — Unified feature store, parity, leakage, and fairness safeguards.
- [docs/architecture/planning-and-scheduling.md](docs/architecture/planning-and-scheduling.md) — Plan generation, rubrics, and dynamic schedule recalculation.
- [docs/governance/requirements-traceability.md](docs/governance/requirements-traceability.md) — End-to-end requirement traceability.
- [docs/operations/verification-report.md](docs/operations/verification-report.md) — Verified metrics, automated test evidence, and trade-offs.
- [docs/operations/interactive-walkthrough.md](docs/operations/interactive-walkthrough.md) — Step-by-step 5-minute interactive UI & API walkthrough.
