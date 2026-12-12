# 09 — Technology Stack & Justification

**Purpose:** Document and justify every major tool choice, alternatives considered, trade-offs, licensing/cost, and fit to the platform's engineering constraints.
**Status:** Implemented cross-platform stack (`Enterprise-SkillOps-AI-Pipeline`, Docker + Windows/Linux/macOS).

> The platform adopts a zero-cost, offline-capable open-source baseline: Python, FastAPI, Streamlit, Pandas, Pydantic, SQLite, DuckDB, ChromaDB, Docker, and Pytest, with clean repository interfaces for cloud scale-out.

---

## 1. Selection criteria

| Criterion | Weight | Why |
|---|---|---|
| Free/open source, no paid API | Must | Local-first architecture; offline reliability |
| Local/offline operation | Must | Privacy, reproducibility, zero external lock-in |
| Fast iteration | High | Modular monolith, rapid feature delivery |
| Typed contracts/validation | High | Quality gates and API reliability |
| Embedded/zero-ops | High | No external cluster required; lightweight repository |
| Testability | High | Leakage, fairness, parity, E2E tests |
| Explainability | High | HITL and audit requirements |
| Windows/Linux/macOS portability | High | Cross-platform Docker Compose + native Python |
| Production evolution path | Medium | Architecture credibility |
| Small footprint | Medium | Fast clone and clean packaging |

---

## 2. Stack summary

| Layer | Technology | Version (proposed) | Role | Licence | Cost |
|---|---|---|---|---|---|
| Language | Python | 3.10+ (env has 3.10.10) | Core implementation | PSF | Free |
| API | FastAPI + Uvicorn | latest stable | Typed REST API, OpenAPI | MIT/BSD | Free |
| Validation | Pydantic | v2 | Schemas, settings, contracts | MIT | Free |
| Dataframes | Pandas | 2.x | Transformations, profiling | BSD-3 | Free |
| OLAP/SQL | DuckDB | 1.x | Analytical warehouse, Parquet SQL | MIT | Free |
| OLTP/online | SQLite | 3.x (stdlib) | Plans, timelines, events, audit, online features | Public domain | Free |
| Vector store | ChromaDB | 0.5.x | Local document retrieval | Apache-2.0 | Free |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (optional) | latest stable | Local embeddings | Apache-2.0 | Free |
| UI | Streamlit | 1.x | Demo console and dashboards | Apache-2.0 | Free |
| Testing | Pytest + pytest-cov | latest stable | Unit/integration/E2E/leakage/fairness | MIT | Free |
| DAG utility | NetworkX | 3.x | Prerequisite graph/topological sort | BSD-3 | Free |
| HTTP client | HTTPX | latest stable | Connector/API tests | BSD-3 | Free |
| Templating | Jinja2 | 3.x | Report/plan rendering | BSD-3 | Free |
| Config | PyYAML | 6.x | Policies/thresholds | MIT | Free |
| Documents | python-docx, pypdf | latest stable | DOCX/PDF text extraction | MIT/BSD | Free |
| Lint/type | Ruff, mypy | latest stable | Code quality | MIT | Free |
| Diagrams | Mermaid | — | Architecture/sequence diagrams | MIT | Free |
| Version control | Git | — | Code/version lineage | GPL-2.0 | Free |
| PDF (report) | Pandoc or WeasyPrint | latest stable | Markdown → PDF | GPL/BSD | Free |

Optional: **Ollama** with a small local model for natural-language drafting, behind an interface. Not required; deterministic templates are the default.

---

## 3. Layer-by-layer justification

### 3.1 Python

**Why:** Broad ecosystem for data, APIs, testing, and NLP; runs identically across Windows, Linux, and macOS (via Docker or native venv); easy for engineers to reproduce.

**Alternatives:** Java/Kotlin (strong typing but slower prototyping), Node/TypeScript (good APIs but weaker data/ML ecosystem), R (analysis-only).

**Trade-off:** Runtime performance and packaging are weaker than compiled languages; acceptable for a prototype.

### 3.2 FastAPI + Pydantic

**Why:**
- Typed request/response models align with schema validation and quality gates.
- Automatic OpenAPI docs make the demo and evaluation easier.
- Dependency injection supports RBAC/purpose checks.
- Pydantic v2 is fast and expressive for nested contracts.

**Alternatives:** Flask (simpler, less typing), Django REST (heavier), Litestar (less familiar).

**Trade-off:** Async complexity; use sync handlers where simpler.

### 3.3 Pandas

**Why:** Familiar transformation/profiling API; works with Parquet/DuckDB; sufficient for synthetic scale.

**Alternatives:** Polars (faster, less familiar), PySpark (overkill), SQL-only (less flexible for feature logic).

**Trade-off:** Memory overhead; fine for prototype. Use DuckDB SQL for large aggregations.

### 3.4 DuckDB

**Why:**
- Embedded OLAP with no server.
- Reads/writes Parquet; excellent for star schemas and analytical queries.
- Supports point-in-time SQL and window functions.
- Zero-ops and free.

**Alternatives:** SQLite (weaker analytics), PostgreSQL (server), Snowflake/BigQuery (paid/cloud).

**Trade-off:** Single-writer limitations; orchestrator owns writes.

### 3.5 SQLite

**Why:**
- Stdlib, zero-ops, ACID, WAL mode.
- Ideal for OLTP state, approvals, events, audit and online features.
- Easy backup as a file; perfect for demo.

**Alternatives:** PostgreSQL (production), DuckDB (not OLTP), in-memory stores (no durability).

**Trade-off:** Concurrency limits; use short transactions, single-writer batch, and document the PostgreSQL evolution path.

### 3.6 ChromaDB

**Why:**
- Local persistent vector store with metadata filters.
- Simple Python API; no server required.
- Supports collections for JDs, rubrics, PoC briefs and redacted notes.
- Free/open source.

**Alternatives:** FAISS (no metadata/persistence layer), Qdrant/Weaviate (server), pgvector (requires Postgres), paid vector DBs.

**Trade-off:** Less mature than managed stores; version/persistence quirks. Mitigation: pin version, rebuild index from Silver, store embedding model metadata.

### 3.7 Streamlit

**Why:**
- Fastest way to build role-based demo screens and dashboards.
- Python-only; no front-end build.
- Good for quality/quarantine, plan diff, drift and audit views.

**Alternatives:** React (more work), Gradio (ML demos), Dash (more configurable).

**Trade-off:** Limited complex UI/state; sufficient for a 5-minute demo.

### 3.8 Pytest

**Why:**
- Standard Python testing; fixtures for synthetic cases.
- Easy to test leakage, parity, fairness, RBAC and E2E flows.
- Coverage and parametrization.

**Alternatives:** unittest (verbose), nose (deprecated).

**Trade-off:** None significant.

### 3.9 Supporting libraries

| Library | Why | Alternative |
|---|---|---|
| NetworkX | Prerequisite DAG, topological sort, cycle detection | Custom graph code |
| HTTPX | Connector tests and async HTTP | requests |
| Jinja2 | Plan/report templates | f-strings |
| PyYAML | Human-readable policies/thresholds | JSON/TOML |
| python-docx/pypdf | Resume/JD/brief extraction | pdfplumber, OCR |
| Ruff | Fast lint/format | flake8/black |
| mypy | Static typing | pyright |
| Pandoc/WeasyPrint | Markdown → PDF report | Word export |

### 3.10 Optional local AI

| Component | Role | Default | Fallback |
|---|---|---|---|
| Embeddings | Semantic retrieval | `all-MiniLM-L6-v2` via sentence-transformers | Deterministic TF-IDF/hashing embeddings |
| LLM | Natural-language drafting/explanation | Disabled | Jinja2 templates + structured rationale |
| Local LLM runtime | Offline generation | Ollama (optional) | None |

**Why optional:** The core planning and evaluation engine runs deterministically using rules, scoring, and local retrieval; an LLM is optional behind a clean adapter interface to keep execution offline, explainable, and reproducible.

---

## 4. Architecture fit

| Requirement | Stack fit |
|---|---|
| Batch ingestion | Python connectors + Pandas + DuckDB/Parquet |
| On-demand API | FastAPI + Pydantic |
| Event-driven | SQLite outbox + Python listener |
| Bronze/Silver/OLAP | Filesystem/Parquet + DuckDB |
| Vector store | ChromaDB |
| OLTP | SQLite |
| Feature store | Parquet/DuckDB offline + SQLite online + registry |
| Plan engine | Python + NetworkX + deterministic rules |
| UI | Streamlit |
| Testing | Pytest |
| Versioning | Git + SHA-256 manifests + SQLite registry |
| Observability | Structured JSON logs + SQLite metrics + Streamlit dashboards |
| Offline/no paid APIs | All components local/open source |

---

## 5. Alternatives considered (and why not)

| Alternative | Why not for local/pilot baseline | When it would be right |
|---|---|---|
| PostgreSQL | Server setup/ops; overkill for laptop demo | Production OLTP/concurrency |
| Kafka/SQS | Infrastructure and operational overhead | High-throughput event fan-out |
| Airflow/Prefect/Dagster | Heavy dependency; custom DAG is enough for 15 stages | Production scheduling/observability |
| Feast/MLflow | Additional services; lightweight embedded registry fits the local-first baseline | Mature enterprise feature/model platform |
| Spark | Cluster overhead; synthetic data is small | Large-scale ETL |
| Managed vector DB | Cost/network; violates offline constraint | Scale/HA/security |
| Paid LLM APIs | Violates user constraint; privacy/reproducibility | If approved and governed |
| Microservices | Too much operational complexity | Large team/independent scaling |
| React front end | Slower to build; Streamlit suffices | Polished product UI |
| Cloud warehouse | Cost/network; not needed | Enterprise scale |

---

## 6. Offline/no-paid-API compliance

| Check | Design |
|---|---|
| Core plan generation | Deterministic Python rules; no network |
| Retrieval | Local ChromaDB + local embeddings (or fallback) |
| Document parsing | Local libraries |
| UI/API | Localhost |
| Events | Local SQLite outbox |
| Model downloads | One-time setup only; cache model; fallback if unavailable |
| Telemetry | Disabled; no external analytics |
| Secrets | None required for core |
| Demo | Runs with network disconnected |

**Caveat:** Installing dependencies and downloading the embedding model requires network once. The submitted demo should either bundle a small cached model (if size permits) or use the deterministic fallback. This is documented as a demo risk.

---

## 7. Runtime and portability

| Aspect | Decision |
|---|---|
| OS | Windows 10/11 and Linux |
| Python | 3.10+ |
| Processes | FastAPI, Streamlit, orchestrator, event listener (can be combined for demo) |
| Storage | Local directories; paths from config |
| Concurrency | SQLite WAL; DuckDB single writer |
| Timezone | UTC storage; Asia/Kolkata display/scheduling |
| Packaging | `pyproject.toml` + `requirements.txt` + `Dockerfile` + `docker-compose.yml` |
| Repository hygiene | Code, configs, docs & small sample outputs only; exclude runtime DBs, model weights, Chroma persistence |

---

## 8. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Embedding model download blocked | Medium | Retrieval degraded | Deterministic fallback; cache model |
| ChromaDB version/persistence issues | Medium | Index loss | Pin version; rebuild from Silver; export metadata |
| SQLite lock contention | Medium | API errors | WAL; short transactions; retry; queue writes |
| DuckDB writer conflict | Medium | Batch failure | Single-writer orchestrator; retry |
| Pandas memory | Low | Slow demo | Small synthetic data; DuckDB SQL |
| Streamlit state limits | Medium | UI complexity | Keep screens simple; API-driven |
| Windows path issues | Medium | Setup failures | `pathlib`; config paths; tests |
| Dependency drift | Medium | Reproducibility | Pin versions; lock file |
| Repository bloat | Medium | Slow clones / CI | Exclude runtime DBs and model weights via `.gitignore` |
| Walkthrough overruns | Medium | Poor demo flow | Scripted walkthrough; pre-seeded deterministic data |

---

## 9. Cost and licensing summary

| Item | Cost |
|---|---|
| Python, FastAPI, Pydantic, Pandas, DuckDB, SQLite, ChromaDB, Streamlit, Pytest | ₹0 |
| Embedding model (open source) | ₹0 |
| Optional Ollama/local model | ₹0 |
| Diagrams/report tooling | ₹0 |
| Cloud/paid APIs | Not used |
| **Total** | **₹0** |

All selected licences permit commercial and open-source use (review licences before redistribution; never commit model weights).

---

## 10. Acceptance criteria

- [ ] Every major component has a justification and alternative.
- [ ] All components are free and can run locally.
- [ ] No paid API is required in the core path.
- [ ] The stack covers all five storage layers and three execution modes.
- [ ] Testing/versioning/observability are covered.
- [ ] Risks and fallbacks are documented.
- [x] Offline, zero-paid-API, and cross-platform Docker constraints are addressed.

---

## 11. Related documents

- Architecture: `architecture/system-architecture.md`
- Directory layout: `operations/directory-structure.md`
- Roadmap: `operations/delivery-roadmap.md`
- Ambiguities (LLM/embedding policy): `governance/open-decisions.md`
