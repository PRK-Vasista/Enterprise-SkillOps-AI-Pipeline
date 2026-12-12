# 14 — Architecture Assumptions & Open Governance Decisions

**Project:** `Enterprise-SkillOps-AI-Pipeline`
**Purpose:** Separate explicit engineering defaults from policy decisions that require enterprise stakeholder (HR, Legal/DPO, L&D, Engineering) sign-off before production deployment.

---

## 1. Open Policy & Configuration Decisions

| ID | Decision Area | Impact | Implemented Default (Configurable) | Stakeholder Owner | Production Blocker? |
|---|---|---|---|---|---|
| AMB-05 | Real-time schedule-recalculation SLA | NFR, event transport | Proposed p95 ≤ 5 s API, ≤ 60 s E2E | Platform / L&D | No |
| AMB-06 | Plan relevance & rubric clarity KPI formulas | Analytics / OLAP | Plan approval rate without material edit; inter-rater consistency | L&D | No |
| AMB-07 | Fairness parity groups & threshold | Feature fairness reporting | Max−min plan coverage/quality gap ≤ 0.10 across shift/leave groups with small-cell suppression | HR / Legal / L&D | **Yes** |
| AMB-08 | DPDP consent copy, retention periods, and erasure SLA | Governance / storage | Purpose-scoped consent, per-class retention policy, lineage-driven rights workflow; requires legal review | HR / Legal / DPO | **Yes** |
| AMB-09 | Feedback conflict detection threshold | Quality gate `G5` | Configurable rules: opposing recommendations, rating-summary polarity mismatch, score gap ≥ 2 | L&D / HR | No |
| AMB-10 | Enterprise HRMS/ATS/LMS source schemas | Ingestion contracts | Canonical Pydantic schemas (`docs/11`); align with upstream data owners | HR / L&D / IT | **Yes** (prod) |
| AMB-11 | Approval SLAs & promotion committee quorum | HITL workflow | Manager + L&D plan approval; Promotion Committee decides promotions; 2-business-day SLA | HR / L&D | No |
| AMB-12 | Hard-deadline infeasibility policy | Schedule engine | Never silently move hard deadlines; escalate 4 explicit options (add hours, move deadline, descope, escalate gap) | PoC / Delivery / L&D | **Yes** |
| AMB-13 | Document precedence (JD vs. Week-1 notes vs. PoC brief) | Reconciliation | Official JD authoritative for core role; PoC brief authoritative for shift scope; Week-1 notes extend context; conflicts flagged | L&D / HR | No |
| AMB-14 | Outdated JD/rubric version rule | Quality gate `G3` | Quarantine missing version, superseded status, expired effective window, or retired IDs | L&D | No |
| AMB-15 | Deterministic core vs. optional LLM / embeddings | Intelligence stack | Deterministic rules/scoring + local hashing embeddings by default; optional local LLM/embeddings behind adapter | Architecture | No |
| AMB-16 | Reviewer assignment & conflict-of-interest fallback | Evaluation workflow | Module-type reviewer routing (SME / Manager / PoC Manager) with HR/L&D reassignment fallback | L&D | No |
| AMB-17 | Production scale & concurrency targets | Storage topology | Embedded SQLite/DuckDB/ChromaDB for local/pilot; Postgres + Iceberg/Snowflake + Qdrant + Kafka for enterprise scale | Platform | No |
| AMB-18 | Enterprise authentication / SSO | Security | Demo actor headers locally; production OIDC/SSO/JWT + service-layer RBAC | IT / Security | **Yes** (prod) |
| AMB-19 | Working week, holidays & timezone | Scheduling | Mon–Fri working week, `Asia/Kolkata` scheduling display, UTC storage | HR | No |
| AMB-20 | Event transport & webhook standard | Event-driven layer | SQLite transactional outbox + poller locally; Kafka/SQS in production | Platform | No |
| AMB-22 | Schedule recalculation autonomy boundary | HITL governance | Automatic draft recalculation + mandatory human approval before activating new timeline versions | L&D | No |
| AMB-23 | Skill-lift measurement formula | Evaluation analytics | Pre- vs. post-training rubric competency delta and pass rate | L&D | No |
| AMB-24 | Default plan time horizons | Plan engine | Onboarding 12 weeks, promotion cycle, PoC delivery window (YAML configurable) | L&D | No |
| AMB-25 | Multi-tenancy posture | Architecture | Single enterprise tenant in current baseline | Architecture | No |
| AMB-26 | Data residency & cross-border transfer | DPDP compliance | Local-only processing; zero external paid API calls | Legal / DPO | **Yes** |
| AMB-27 | Audit retention & tamper-evidence | Compliance | Append-only audit table with hash-chain design; 7-year configurable retention | Compliance | No |
| AMB-30 | Ad-hoc document ingestion scope | Ingestion / Vector | Transcripts, KT docs, meeting notes, PoC briefs (opt-in for email exports) | L&D | No |

---

## 2. Engineering Assumptions Register

| ID | Assumption | Rationale |
|---|---|---|
| ASM-01 | Single enterprise, single tenant | Pilot/local baseline |
| ASM-02 | English content; UTC storage / `Asia/Kolkata` scheduling display | Standard enterprise convention |
| ASM-05 | Weekly learning hours are HRMS/calendar-derived | No invasive time-tracking agent |
| ASM-06 | Linear module effort hours with prerequisite DAG ordering | Explainable capacity scheduling |
| ASM-07 | Hard prerequisites block; soft prerequisites advise | Standard learning catalogue semantics |
| ASM-08 | PoC/delivery milestones are hard deadlines; learning end dates are soft | Protects business commitments |
| ASM-09 | Promotion/PoC outcomes are labels only, never inference features | Prevents future-outcome leakage |
| ASM-10 | Protected attributes are strictly excluded from all features | Privacy & fairness by design |
| ASM-11 | Approved leave & rotational shifts affect capacity only | Prevents unfair capability penalties |
| ASM-12 | Deterministic local hashing embeddings by default | Zero network/model download failure modes |
| ASM-13 | Zero paid external APIs in the core pipeline | Local-first, predictable cost, privacy-preserving |
| ASM-15 | SQLite WAL + DuckDB + ChromaDB via Docker named volume | Zero-ops cross-platform local reproducibility |
| ASM-20 | Synthetic fixtures contain zero real personal data | Safe for local testing & open repositories |

---

## 3. Decisions Deferred to Enterprise Legal / HR Before Production

1. Final DPDP legal basis and employee consent wording (`AMB-08`).
2. Binding retention periods, legal-hold rules, and automated deletion SLAs (`AMB-08`).
3. Formal fairness group definitions and statistical adverse-impact thresholds (`AMB-07`).
4. Enterprise OIDC/SSO integration, KMS encryption-at-rest, and SIEM audit export (`AMB-18`).
5. Production source-system schema contracts with HRMS, ATS, LMS, and PMO owners (`AMB-10`).

---

## 4. Related Documents

- Traceability: `governance/requirements-traceability.md`
- Architecture: `architecture/system-architecture.md`
- Data quality & DPDP: `architecture/quality-privacy-dpdp.md`
- Implementation report: `operations/verification-report.md`
