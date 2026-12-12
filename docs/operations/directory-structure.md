# 10 — Project Directory Structure

**Status:** Implemented layout for `Enterprise-SkillOps-AI-Pipeline`. Runtime data is generated under `data/runtime/` and gitignored; verified sample outputs are stored under `examples/verified_outputs/`.

---

## 1. Design goals

- Organise assets cleanly **by pipeline stage** (ingestion, quality, storage, features, planning, scheduling, versioning, observability, governance).
- Keep code, configuration, data, artifacts and docs separate.
- Make the five storage layers and three execution modes obvious.
- Keep tests aligned with risk areas: quality, leakage, fairness, parity, RBAC, E2E.
- Avoid committing large/raw/model files to keep the repository lightweight.
- Support Windows, Linux, and macOS via Docker Compose and native Python.

---

## 2. Planned repository tree

```text
Enterprise-SkillOps-AI-Pipeline/
├── README.md
├── pyproject.toml
├── requirements.lock
├── .gitignore
├── .env.example
├── Makefile                      # optional convenience targets
│
├── config/
│   ├── settings.yaml             # paths, runtime, feature flags
│   ├── roles.yaml                # RBAC roles/scopes
│   ├── quality_rules.yaml        # gates, mandatory fields, severities
│   ├── fairness.yaml             # groups, metrics, thresholds
│   ├── schedule_policies.yaml    # buffers, calendars, hard/soft deadlines
│   ├── feature_registry.yaml     # seed definitions (or registry DB)
│   ├── rubric_catalogue.yaml     # seed rubrics
│   └── drift_thresholds.yaml
│
├── data/
│   ├── bronze/                   # raw landing (gitignored)
│   ├── silver/                   # conformed Parquet/DuckDB (gitignored)
│   ├── olap/                     # DuckDB warehouse (gitignored)
│   ├── vector/                   # Chroma persistence (gitignored)
│   ├── oltp/                     # SQLite DB (gitignored)
│   ├── features/                 # offline snapshots (gitignored)
│   ├── quarantine/               # isolated records (gitignored)
│   └── synthetic/                # committed small fixtures
│       ├── case1_onboarding/
│       ├── case2_promotion/
│       ├── case3_poc/
│       ├── case4_malformed/
│       └── catalogue/
│
├── src/
│   └── skillops/
│       ├── __init__.py
│       ├── main.py               # FastAPI app entry
│       ├── settings.py           # Pydantic settings
│       ├── api/
│       │   ├── routes_ingest.py
│       │   ├── routes_plans.py
│       │   ├── routes_events.py
│       │   ├── routes_quality.py
│       │   ├── routes_features.py
│       │   ├── routes_audit.py
│       │   └── dependencies.py   # auth, RBAC, purpose
│       ├── ingestion/
│       │   ├── batch_connectors.py
│       │   ├── document_api.py
│       │   ├── parsers/          # resume, jd, notes, brief, transcript
│       │   ├── chunking.py
│       │   └── manifests.py
│       ├── quality/
│       │   ├── gates.py          # G0–G10
│       │   ├── validators.py     # schema/business rules
│       │   ├── pii.py            # detection/masking
│       │   ├── quarantine.py
│       │   └── profiling.py
│       ├── storage/
│       │   ├── bronze.py
│       │   ├── silver.py
│       │   ├── olap.py
│       │   ├── vector.py
│       │   ├── oltp.py
│       │   └── registry.py
│       ├── features/
│       │   ├── definitions.py
│       │   ├── transforms.py     # shared offline/online logic
│       │   ├── materialize.py
│       │   ├── online.py
│       │   ├── parity.py
│       │   └── leakage.py
│       ├── planning/
│       │   ├── gaps.py
│       │   ├── retrieval.py
│       │   ├── selection.py
│       │   ├── prerequisites.py  # DAG
│       │   ├── scheduler.py
│       │   ├── rubrics.py
│       │   └── rationale.py
│       ├── schedule/
│       │   ├── events.py
│       │   ├── recalculator.py
│       │   ├── diff.py
│       │   └── feasibility.py
│       ├── evaluation/
│       │   ├── scoring.py
│       │   ├── reviewers.py
│       │   └── signoff.py
│       ├── governance/
│       │   ├── rbac.py
│       │   ├── purpose.py
│       │   ├── consent.py
│       │   ├── retention.py
│       │   └── audit.py
│       ├── orchestration/
│       │   ├── dag.py
│       │   ├── runner.py
│       │   ├── retries.py
│       │   ├── outbox.py
│       │   └── listener.py
│       ├── observability/
│       │   ├── logging.py
│       │   ├── metrics.py
│       │   ├── tracing.py
│       │   └── drift.py
│       ├── versioning/
│       │   ├── manifests.py
│       │   ├── registry.py
│       │   └── rollback.py
│       └── ui/
│           ├── app.py
│           ├── pages/
│           │   ├── quality.py
│           │   ├── plans.py
│           │   ├── timelines.py
│           │   ├── features.py
│           │   ├── drift.py
│           │   └── audit.py
│           └── components.py
│
├── pipelines/
│   ├── batch/
│   │   ├── nightly_ingest.py
│   │   ├── promotion_sweep.py
│   │   └── drift_report.py
│   ├── ondemand/
│   │   ├── week1_plan.py
│   │   ├── promotion_plan.py
│   │   └── poc_plan.py
│   └── events/
│       ├── schedule_change.py
│       ├── leave_approved.py
│       └── deadline_moved.py
│
├── tests/
│   ├── conftest.py
│   ├── fixtures/                 # synthetic records, golden outputs
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── quality/                  # valid vs malformed gates
│   ├── leakage/                  # canaries
│   ├── fairness/                 # parity tests
│   ├── parity/                   # offline vs online
│   ├── rbac/                     # field-level access
│   └── reproducibility/          # replay/rollback
│
├── scripts/
│   ├── seed_synthetic_data.py
│   ├── build_vector_index.py
│   ├── run_batch.py
│   ├── run_demo.py
│   ├── export_report.py
│   └── check_payload_size.py
│
├── artifacts/                    # generated, gitignored except samples
│   ├── plans/
│   ├── timelines/
│   ├── evaluations/
│   ├── reports/
│   ├── logs/
│   └── sample_outputs/           # committed small examples
│
├── demo/
│   ├── demo_script.md
│   ├── demo_data_manifest.json
│   └── screenshots/
│
└── docs/
    ├── README.md
    ├── architecture/conops-and-metrics.md
    ├── governance/requirements-traceability.md
    ├── architecture/system-architecture.md
    ├── architecture/ingestion-and-storage.md
    ├── architecture/quality-privacy-dpdp.md
    ├── architecture/feature-store-and-fairness.md
    ├── architecture/planning-and-scheduling.md
    ├── architecture/versioning-and-observability.md
    ├── architecture/technology-stack.md
    ├── operations/directory-structure.md
    ├── architecture/dataset-schema.md
    ├── operations/delivery-roadmap.md
    ├── governance/open-decisions.md
    └── operations/verification-report.md
```

---

## 3. Directory-to-pipeline-stage mapping

| Pipeline stage | Directories | Key artefacts |
|---|---|---|
| Ingestion | `src/skillops/ingestion/`, `pipelines/batch/`, `pipelines/ondemand/` | Connectors, parsers, manifests |
| Quality gates | `src/skillops/quality/`, `tests/quality/` | Gate rules, quarantine, PII |
| Storage | `src/skillops/storage/`, `data/{bronze,silver,olap,vector,oltp}/` | Layer repositories |
| Feature store | `src/skillops/features/`, `config/feature_registry.yaml` | Transforms, snapshots, parity |
| Plan & evaluation | `src/skillops/planning/`, `src/skillops/evaluation/` | Plans, rubrics, reviewers |
| Schedule engine | `src/skillops/schedule/`, `pipelines/events/` | Recalculation, diff |
| Governance | `src/skillops/governance/`, `config/roles.yaml` | RBAC, consent, audit |
| Orchestration | `src/skillops/orchestration/`, `pipelines/` | DAG, retries, outbox |
| Observability | `src/skillops/observability/`, `artifacts/logs/` | Logs, metrics, drift |
| Versioning | `src/skillops/versioning/`, `config/` | Manifests, registry, rollback |
| UI/demo | `src/skillops/ui/`, `demo/` | Streamlit screens, script |

---

## 4. Naming and coding conventions (planned)

| Element | Convention | Example |
|---|---|---|
| Python modules | snake_case | `quality/gates.py` |
| Classes | PascalCase | `QuarantineService` |
| Functions | snake_case | `recalculate_timeline` |
| Constants | UPPER_SNAKE | `MAX_RETRIES` |
| Business IDs | Prefix + number | `EMP-1001`, `JD-045`, `MOD-JAVA-101`, `PLAN-1001` |
| Event types | PascalCase | `ScheduleChanged` |
| Feature names | snake_case, unit-suffixed where useful | `weekly_available_learning_hours` |
| Config | YAML, versioned | `quality_rules.yaml` |
| Tests | `test_<behaviour>.py` | `test_prerequisite_invariant.py` |
| Artifacts | `<type>_<id>_v<n>.<ext>` | `plan_PLAN-1001_v2.json` |

---

## 5. Configuration and secrets

| Item | Approach |
|---|---|
| Paths | `config/settings.yaml` + env overrides |
| Roles/scopes | `config/roles.yaml` |
| Quality thresholds | `config/quality_rules.yaml` |
| Fairness groups/thresholds | `config/fairness.yaml` |
| Schedule buffers/calendars | `config/schedule_policies.yaml` |
| Drift thresholds | `config/drift_thresholds.yaml` |
| Secrets | `.env` (gitignored); none required for core demo |
| Demo auth | Local tokens/users in a demo config, clearly labelled |
| Environment | Python 3.10+, pinned dependencies |

**Rule:** no secrets, real PII, or production credentials in the repository.

---

## 6. Data and artifact hygiene

| Path | Committed? | Reason |
|---|---|---|
| `data/synthetic/` | Yes (small fixtures) | Reproducible demo |
| `data/{bronze,silver,olap,vector,oltp}/` | No | Generated/large |
| `artifacts/{plans,timelines,logs}/` | No (except samples) | Generated |
| `examples/verified_outputs/` | Yes (small) | Report/demo evidence |
| `demo/screenshots/` | Yes (small) | Report/demo |
| Model weights | No | Size/licence |
| Chroma persistence | No | Rebuildable |
| `.env` | No | Secrets |
| `__pycache__`, `.pytest_cache`, `.ruff_cache` | No | Noise |

`.gitignore` will cover data, caches, artifacts (except samples), models and secrets.

---

## 7. Repository & Release Packaging Hygiene

### 7.1 Tracked in Repository

- Source code (`src/`, `scripts/`, `tests/`).
- Containerization (`Dockerfile`, `docker-compose.yml`, `.dockerignore`).
- Policy configs (`config/`).
- Architecture & engineering docs (`docs/`).
- Walkthrough guide (`docs/operations/interactive-walkthrough.md`).
- Verified exported sample outputs (`examples/verified_outputs/`).
- `pyproject.toml`, `requirements.txt`, `README.md`.

### 7.2 Excluded from Git (`.gitignore`)

- Embedding model weights.
- Chroma persistence and generated indexes (`data/runtime/`).
- Generated runtime databases (`*.db`, `*.duckdb`, `*.parquet`).
- Full runtime logs and local `.env` secrets.

### 7.3 Payload Footprint Check

- `scripts/check_payload_size.py` audits the tracked repository payload (excluding runtime data) to prevent accidental commits of large binaries or raw databases.

---

## 8. Test directory mapping

| Test area | Directory | What it proves |
|---|---|---|
| Unit | `tests/unit/` | Formulas, DAG, diff, masking |
| Integration | `tests/integration/` | Storage + API + orchestration |
| E2E | `tests/e2e/` | Three tracks + malformed case |
| Quality | `tests/quality/` | Pass/quarantine/fallback |
| Leakage | `tests/leakage/` | Future/outcome exclusion |
| Fairness | `tests/fairness/` | Parity thresholds |
| Parity | `tests/parity/` | Offline/online equality |
| RBAC | `tests/rbac/` | Field/role restrictions |
| Reproducibility | `tests/reproducibility/` | Replay/rollback |

---

## 9. Acceptance criteria

- [x] Tree maps every pipeline stage to a dedicated module directory.
- [x] Data, code, config, docs and exported sample outputs are separated.
- [x] Large files are excluded and packaging rules enforced via `.gitignore` and `check_payload_size.py`.
- [x] Tests cover quality, leakage, fairness, parity, RBAC and reproducibility.
- [x] Naming/config conventions are explicit.

---

## 10. Related documents

- Stack: `architecture/technology-stack.md`
- Roadmap: `operations/delivery-roadmap.md`
- Dataset schemas: `architecture/dataset-schema.md`
- Implementation report: `operations/verification-report.md`
