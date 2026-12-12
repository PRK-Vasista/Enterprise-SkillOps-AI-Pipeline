# Verified Sample Outputs (Generated from End-to-End Pipeline)

- **Pipeline Run ID:** `RUN-a0a04a066c07`
- **Dataset Version:** `v1` (`code_git_sha`: `a7725c8`)
- **Quality Gates:** `256 PASS / 12 QUARANTINE` (Pass rate: `95.52%`)
- **Feature Parity Failures:** `0` across `11` employees
- **Fairness Status:** `PASS`

## Three Employee Cases — Before vs. After Schedule Disruption (6 -> 1.5 h/week)

| Case | Employee | Track | Modules / Hours | Completed | Before End | Disruption Effective | After End | Shift (Days) | Feasibility | Prereqs Intact |
|---|---|---|---|---:|---|---|---|---:|---|---|
| `case_1_onboarding` | `EMP-1001` | onboarding | 8 / 70h | 20h | 2027-01-29 | 2026-12-14 | 2027-08-06 | +189 | **FEASIBLE** | True |
| `case_2_promotion` | `EMP-2045` | promotion | 7 / 62h | 44h | 2027-01-29 | 2027-01-04 | 2027-03-26 | +56 | **FEASIBLE** | True |
| `case_3_poc_shift` | `EMP-3077` | poc | 6 / 48h | 28h | 2026-12-25 | 2026-12-07 | 2027-03-12 | +77 | **INFEASIBLE** | True |

## Case 4 — Quality Gate Quarantine Breakdown

| Reason Code | Count |
|---|---:|
| `FEEDBACK_CONFLICT` | 4 |
| `PII_EXPOSED` | 3 |
| `SCHEMA_INVALID` | 2 |
| `PREREQUISITE_CYCLE` | 1 |
| `OUTDATED_VERSION` | 1 |
| `LOW_EXTRACTION_CONFIDENCE` | 1 |

