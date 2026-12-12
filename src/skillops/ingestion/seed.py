from __future__ import annotations

from typing import Any

from skillops.core.db import Database
from skillops.ingestion.synthetic import build_batch, build_cycle_catalogue, build_malformed_records
from skillops.core.logging_config import get_logger
from skillops.quality.service import QualityService
from skillops.core.settings import Settings
from skillops.core.utils import write_json

logger = get_logger(__name__)


class SyntheticSeeder:
    """
    Purpose: Generate and ingest deterministic synthetic datasets (valid cases, malformed Case 4, and prerequisite cycles).
    Inputs: db (Database), settings (Settings), quality (QualityService).
    Outputs: SyntheticSeeder populating Bronze, Silver, and Quarantine layers reproducibly.
    """

    def __init__(self, db: Database, settings: Settings, quality: QualityService):
        self.db = db
        self.settings = settings
        self.quality = quality

    def save_fixtures(self) -> dict[str, str]:
        """
        Purpose: Write deterministic synthetic fixture JSON bundles to disk for inspection and replay.
        Inputs: None.
        Outputs: dict[str, str] paths to dataset, malformed, and cycle fixture JSON files.
        """
        batch = build_batch()
        dataset_path = self.settings.synthetic_dir / "dataset.json"
        malformed_path = self.settings.synthetic_dir / "malformed_variants.json"
        cycle_path = self.settings.synthetic_dir / "cycle_catalogue.json"
        write_json(dataset_path, batch.model_dump(mode="json"))
        write_json(
            malformed_path,
            [{"entity_type": entity_type, "payload": payload} for entity_type, payload in build_malformed_records()],
        )
        modules, prerequisites = build_cycle_catalogue()
        write_json(
            cycle_path,
            {
                "modules": [module.model_dump(mode="json") for module in modules],
                "prerequisites": [prerequisite.model_dump(mode="json") for prerequisite in prerequisites],
            },
        )
        return {
            "dataset": str(dataset_path),
            "malformed": str(malformed_path),
            "cycle": str(cycle_path),
        }

    def seed(self, force: bool = False) -> dict[str, Any]:
        """
        Purpose: Ingest all synthetic source batches, malformed records, and cycle fixtures through QualityService gates.
        Inputs: force (bool) whether to truncate existing tables before reseeding.
        Outputs: dict[str, Any] ingestion pass/quarantine summary counts and fixture paths.
        """
        if self.db.count("employees") and not force:
            logger.info("Seed skipped: runtime database already populated")
            return {
                "skipped": True,
                "reason": "employees already exist; pass force=true to reseed",
                "employees": self.db.count("employees"),
            }
        logger.info("Starting synthetic dataset seed (force=%s)", force)
        if force:
            self.db.clear_all()
        fixtures = self.save_fixtures()
        batch = build_batch()
        counts = self.quality.ingest_batch(batch, source_system="synthetic")
        malformed_counts = {"pass": 0, "quarantine": 0, "records": []}
        for entity_type, payload in build_malformed_records():
            result = self.quality.ingest_raw(entity_type, payload, source_system="synthetic_malformed")
            if result["status"] == "PASS":
                malformed_counts["pass"] += 1
            else:
                malformed_counts["quarantine"] += 1
            malformed_counts["records"].append(result)
        cycle_modules, cycle_prerequisites = build_cycle_catalogue()
        cycle_counts = {"pass": 0, "quarantine": 0}
        for module in cycle_modules:
            result = self.quality.ingest_raw(
                "learning_module", module.model_dump(mode="json"), source_system="synthetic_cycle"
            )
            cycle_counts[result["status"].lower()] += 1
        for prerequisite in cycle_prerequisites:
            result = self.quality.ingest_raw(
                "module_prerequisite", prerequisite.model_dump(mode="json"), source_system="synthetic_cycle"
            )
            cycle_counts[result["status"].lower()] += 1
        result_summary = {
            "skipped": False,
            "fixtures": fixtures,
            "valid": counts,
            "malformed": malformed_counts,
            "cycle": cycle_counts,
            "employees": self.db.count("employees"),
            "quarantine": self.db.count("quarantine_records", "status='OPEN'"),
        }
        logger.info(
            "Seed complete: employees=%d open_quarantine=%d",
            result_summary["employees"],
            result_summary["quarantine"],
        )
        return result_summary
