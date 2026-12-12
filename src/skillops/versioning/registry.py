from __future__ import annotations

from datetime import date
import os
from pathlib import Path
import subprocess
from typing import Any

from skillops.core.db import Database
from skillops.core.logging_config import get_logger
from skillops.core.settings import Settings
from skillops.storage.olap import OlapStore
from skillops.core.utils import json_dumps, json_loads, sha256_text, utcnow_iso

logger = get_logger(__name__)


class VersionRegistry:
    """
    Purpose: Maintain immutable version manifests across datasets, YAML policy rules, features, plans, timelines, and Git SHA.
    Inputs: db (Database), settings (Settings), olap (OlapStore).
    Outputs: VersionRegistry supporting reproducible manifests and plan snapshot integrity verification.
    """

    def __init__(self, db: Database, settings: Settings, olap: OlapStore):
        self.db = db
        self.settings = settings
        self.olap = olap

    def register_rules(self) -> list[dict[str, Any]]:
        """
        Purpose: Hash all YAML policy files in config/ and register their SHA-256 versions in rule_versions.
        Inputs: None.
        Outputs: list[dict[str, Any]] registered rule_name and version entries.
        """
        rows: list[dict[str, Any]] = []
        for path in sorted(self.settings.config_dir.glob("*.yaml")):
            content = path.read_text(encoding="utf-8")
            version = sha256_text(content)[:12]
            self.db.insert(
                "rule_versions",
                {
                    "rule_name": path.stem,
                    "version": version,
                    "content_hash": sha256_text(content),
                    "created_at": utcnow_iso(),
                    "status": "active",
                },
            )
            rows.append({"rule_name": path.stem, "version": version})
        return rows

    def schema_hash(self) -> str:
        """
        Purpose: Compute a deterministic SHA-256 fingerprint of all SQLite table definitions.
        Inputs: None.
        Outputs: str hex digest.
        """
        rows = self.db.query(
            "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        return sha256_text(json_dumps(rows))

    def resolve_git_sha(self) -> str:
        """
        Purpose: Resolve the active Git commit SHA via LD_GIT_SHA env var or git rev-parse, falling back safely if unavailable.
        Inputs: None.
        Outputs: str short commit hash or 'untracked-snapshot'.
        """
        env_sha = os.environ.get("LD_GIT_SHA", "").strip()
        if env_sha:
            return env_sha
        try:
            proc = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=self.settings.project_root,
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
            sha = proc.stdout.strip()
            if sha:
                return sha
        except Exception:
            pass
        return "untracked-snapshot"

    def create_dataset_version(self, version: str = "v1", status: str = "READY") -> dict[str, Any]:
        """
        Purpose: Record an immutable dataset snapshot manifest linking row counts, schema hash, policy hashes, and Git SHA.
        Inputs: version (str), status (str).
        Outputs: dict[str, Any] persisted dataset version payload.
        """
        rules = self.register_rules()
        row_counts = self.db.row_counts()
        payload = {
            "dataset_name": "ld_competency_synthetic",
            "version": version,
            "snapshot_uri": str(self.settings.synthetic_dir / "dataset.json"),
            "row_counts_json": json_dumps(row_counts),
            "schema_hash": self.schema_hash(),
            "code_git_sha": self.resolve_git_sha(),
            "upstream_versions_json": json_dumps(
                {
                    "feature_version": "1.0",
                    "rules": rules,
                    "synthetic_dataset": version,
                }
            ),
            "created_at": utcnow_iso(),
            "status": status,
        }
        self.db.insert("dataset_versions", payload)
        logger.info("Registered dataset version=%s git_sha=%s", version, payload["code_git_sha"])
        return {**payload, "row_counts": row_counts}

    def latest_dataset_version(self) -> dict[str, Any] | None:
        """
        Purpose: Fetch the most recently registered dataset version manifest with decoded JSON metadata.
        Inputs: None.
        Outputs: dict[str, Any] | None.
        """
        row = self.db.query_one(
            "SELECT * FROM dataset_versions ORDER BY created_at DESC LIMIT 1"
        )
        if not row:
            return None
        row["row_counts"] = json_loads(row.pop("row_counts_json"), {})
        row["upstream_versions"] = json_loads(row.pop("upstream_versions_json"), {})
        return row

    def manifest(self, dataset_version: str | None = None) -> dict[str, Any]:
        """
        Purpose: Build the complete end-to-end lineage manifest (dataset, features, rules, plans, timelines, OLAP summary).
        Inputs: dataset_version (str | None; defaults to latest).
        Outputs: dict[str, Any] consolidated reproducibility manifest.
        """
        dataset = (
            self.db.query_one(
                "SELECT * FROM dataset_versions WHERE version=? ORDER BY created_at DESC LIMIT 1",
                (dataset_version,),
            )
            if dataset_version
            else self.db.query_one("SELECT * FROM dataset_versions ORDER BY created_at DESC LIMIT 1")
        )
        if dataset:
            dataset["row_counts"] = json_loads(dataset.pop("row_counts_json"), {})
            dataset["upstream_versions"] = json_loads(dataset.pop("upstream_versions_json"), {})
        return {
            "dataset": dataset,
            "feature_definitions": self.db.query(
                "SELECT feature_name, feature_version, status FROM feature_definitions ORDER BY feature_name"
            ),
            "rule_versions": self.db.query(
                "SELECT rule_name, version, content_hash, status FROM rule_versions ORDER BY rule_name"
            ),
            "plans": self.db.query(
                "SELECT plan_id, plan_version, status, created_at FROM plans ORDER BY created_at"
            ),
            "timelines": self.db.query(
                "SELECT timeline_id, plan_id, version, approval_status, created_at FROM timeline_versions ORDER BY created_at"
            ),
            "olap_tables": self.olap.summary(),
        }

    def plan_snapshot(self, plan_id: str, version: int | None = None) -> dict[str, Any] | None:
        """
        Purpose: Retrieve a stored immutable plan snapshot by plan_id and optional version number.
        Inputs: plan_id (str), version (int | None; defaults to latest).
        Outputs: dict[str, Any] | None snapshot record with decoded modules.
        """
        if version is None:
            row = self.db.query_one(
                "SELECT * FROM plan_versions WHERE plan_id=? ORDER BY version DESC LIMIT 1",
                (plan_id,),
            )
        else:
            row = self.db.query_one(
                "SELECT * FROM plan_versions WHERE plan_id=? AND version=?",
                (plan_id, version),
            )
        if not row:
            return None
        row["snapshot"] = json_loads(row.pop("snapshot_json"), {})
        return row

    def snapshot_integrity(self, plan_id: str, version: int | None = None) -> dict[str, Any]:
        """
        Purpose: Verify that a stored plan snapshot contains valid non-empty modules and positive planned hours.
        Inputs: plan_id (str), version (int | None).
        Outputs: dict[str, Any] integrity check status ('PASS'|'FAIL'|'MISSING') and module/hour totals.
        """
        snapshot = self.plan_snapshot(plan_id, version)
        if not snapshot:
            return {"status": "MISSING", "plan_id": plan_id, "version": version}
        modules = snapshot["snapshot"].get("modules", [])
        total_hours = round(sum(float(module.get("planned_hours", 0)) for module in modules), 2)
        return {
            "status": "PASS" if modules and total_hours > 0 else "FAIL",
            "plan_id": plan_id,
            "version": snapshot["version"],
            "modules": len(modules),
            "total_hours": total_hours,
            "reason": snapshot.get("reason"),
        }
