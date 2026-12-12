from __future__ import annotations

import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skillops.core.models import ScheduleChangedEvent
from skillops.core.container import ServiceContainer
from skillops.core.settings import Settings
from skillops.core.utils import json_loads


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def main() -> None:
    out_dir = ROOT / "examples" / "verified_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        settings = Settings(
            project_root=ROOT,
            data_dir=tmp_path / "runtime",
            synthetic_dir=tmp_path / "synthetic",
            config_dir=ROOT / "config",
        )
        settings.ensure_dirs()
        container = ServiceContainer(settings)

        # 1. Run end-to-end pipeline
        run_summary = container.pipeline.run(force_seed=True, include_events=True)
        run_logs = container.db.query("SELECT * FROM run_logs ORDER BY started_at")
        _write_json(
            out_dir / "pipeline_execution_log.json",
            {"run_summary": run_summary, "stage_logs": run_logs},
        )

        # 2. Quality gates & masked quarantine (Case 4 evidence)
        quality_summary = container.quality.quality_summary()
        raw_quarantine = container.db.query("SELECT * FROM quarantine_records ORDER BY detected_at DESC")
        quarantine_records = []
        for row in raw_quarantine:
            row["failed_gate_ids"] = json_loads(row.pop("failed_gate_ids_json"), [])
            row["reason_codes"] = json_loads(row.pop("reason_codes_json"), [])
            quarantine_records.append(container.rbac.quarantine_view(row, "lnd_partner"))
        _write_json(
            out_dir / "quality_and_quarantine.json",
            {"summary": quality_summary, "quarantine_records": quarantine_records},
        )

        # 3. Feature store parity, fairness, drift & version manifest
        all_employees = [r["employee_id"] for r in container.db.query("SELECT employee_id FROM employees ORDER BY employee_id")]
        all_parities = [container.features.parity_report(eid, settings.demo_as_of) for eid in all_employees]
        parity = {
            "checked": len(all_parities),
            "failures": sum(1 for item in all_parities if item["status"] != "PASS"),
            "results": all_parities,
        }
        case_features = {}
        for emp_id in ("EMP-1001", "EMP-2045", "EMP-3077", "EMP-4099"):
            case_features[emp_id] = {
                "online": container.features.get_online(emp_id),
                "offline": container.features.get_offline(emp_id, settings.demo_as_of),
                "parity": container.features.parity_report(emp_id, settings.demo_as_of),
            }
        fairness = container.fairness.report()
        drift = container.drift.latest()
        manifest = container.versions.manifest()
        _write_json(
            out_dir / "features_parity_fairness_drift.json",
            {
                "parity_summary": parity,
                "case_features": case_features,
                "fairness": fairness,
                "drift": drift,
                "version_manifest": manifest,
            },
        )

        # 4. All three employee cases: before and after 6 -> 1.5 h/week schedule disruption
        # Emit a schedule disruption for Case 2 (EMP-2045 Promotion) in this isolated export run
        # so all three tracks have deterministic before/after diffs.
        case2_event = ScheduleChangedEvent(
            employee_id="EMP-2045",
            plan_id="PLAN-EMP-2045-PROMOTION-v1",
            effective_from=date(2027, 1, 4),
            weekly_learning_hours=1.5,
            reason="reduced_learning_capacity",
            hard_deadline=None,
        )
        container.schedules.emit(case2_event, actor_id="EMP-2001", actor_role="manager")

        cases_payload = {}
        for label, plan_id in (
            ("case_1_onboarding", "PLAN-EMP-1001-ONBOARDING-v1"),
            ("case_2_promotion", "PLAN-EMP-2045-PROMOTION-v1"),
            ("case_3_poc_shift", "PLAN-EMP-3077-POC-v1"),
        ):
            plan = container.plans.get_plan(plan_id) or {}
            timeline = (plan.get("timeline_versions") or [None])[0]
            diff = timeline.get("diff", {}) if timeline else {}
            cases_payload[label] = {
                "plan_id": plan.get("plan_id"),
                "employee_id": plan.get("employee_id"),
                "track": plan.get("track"),
                "total_hours": plan.get("total_hours"),
                "completed_hours": plan.get("completed_hours"),
                "remaining_hours": plan.get("remaining_hours"),
                "module_count": len(plan.get("modules", [])),
                "before_disruption": {
                    "start_date": plan.get("start_date"),
                    "end_date": diff.get("old_end_date", plan.get("end_date")),
                    "status": "approved (v1)",
                },
                "after_disruption": {
                    "timeline_id": timeline.get("timeline_id") if timeline else None,
                    "effective_from": timeline.get("effective_from") if timeline else None,
                    "weekly_learning_hours": diff.get("weekly_learning_hours"),
                    "new_end_date": diff.get("new_end_date"),
                    "end_shift_days": diff.get("end_shift_days"),
                    "feasibility": diff.get("feasibility"),
                    "invariants": diff.get("invariants"),
                    "completed_preserved": diff.get("completed_preserved"),
                    "approval_status": timeline.get("approval_status") if timeline else None,
                },
                "modules": [
                    {
                        "sequence_no": m.get("sequence_no"),
                        "module_id": m.get("module_id"),
                        "planned_hours": m.get("planned_hours"),
                        "completed_hours": m.get("completed_hours"),
                        "planned_start": m.get("planned_start"),
                        "planned_end": m.get("planned_end"),
                        "rubric_id": m.get("rubric_id"),
                        "reviewer_role": m.get("reviewer_role"),
                        "status": m.get("status"),
                    }
                    for m in plan.get("modules", [])
                ],
                "module_changes": diff.get("module_changes", []),
            }

        _write_json(out_dir / "three_cases_before_after_disruption.json", cases_payload)

        # 5. Human-readable Markdown summary of the exported outputs
        pass_cnt = int((quality_summary.get("totals") or {}).get("PASS", 0))
        quar_cnt = int((quality_summary.get("totals") or {}).get("QUARANTINE", 0))
        total_cnt = pass_cnt + quar_cnt
        pass_rate = (pass_cnt / total_cnt * 100.0) if total_cnt else 0.0
        lines = [
            "# Verified Sample Outputs (Generated from End-to-End Pipeline)",
            "",
            f"- **Pipeline Run ID:** `{run_summary['run_id']}`",
            f"- **Dataset Version:** `{manifest['dataset']['version']}` (`code_git_sha`: `{manifest['dataset']['code_git_sha']}`)",
            f"- **Quality Gates:** `{pass_cnt} PASS / {quar_cnt} QUARANTINE` (Pass rate: `{pass_rate:.2f}%`)",
            f"- **Feature Parity Failures:** `{parity['failures']}` across `{parity['checked']}` employees",
            f"- **Fairness Status:** `{fairness['status']}`",
            "",
            "## Three Employee Cases — Before vs. After Schedule Disruption (6 -> 1.5 h/week)",
            "",
            "| Case | Employee | Track | Modules / Hours | Completed | Before End | Disruption Effective | After End | Shift (Days) | Feasibility | Prereqs Intact |",
            "|---|---|---|---|---:|---|---|---|---:|---|---|",
        ]
        for label, item in cases_payload.items():
            aft = item["after_disruption"]
            bef = item["before_disruption"]
            feas = (aft.get("feasibility") or {}).get("status", "N/A")
            prereqs = (aft.get("invariants") or {}).get("prerequisites_intact", False)
            lines.append(
                f"| `{label}` | `{item['employee_id']}` | {item['track']} | "
                f"{item['module_count']} / {item['total_hours']:.0f}h | {item['completed_hours']:.0f}h | "
                f"{bef['end_date']} | {aft['effective_from']} | {aft['new_end_date']} | "
                f"+{aft['end_shift_days']} | **{feas}** | {prereqs} |"
            )
        lines.append("")
        lines.append("## Case 4 — Quality Gate Quarantine Breakdown")
        lines.append("")
        lines.append("| Reason Code | Count |")
        lines.append("|---|---:|")
        for entry in quality_summary.get("quarantine_reasons") or []:
            reason = ", ".join(entry.get("reason_codes") or [])
            lines.append(f"| `{reason}` | {entry.get('count', 0)} |")
        lines.append("")
        (out_dir / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Exported sample outputs to {out_dir}")


if __name__ == "__main__":
    main()

