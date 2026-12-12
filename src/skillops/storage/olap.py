from __future__ import annotations

import json
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import duckdb
import pandas as pd

from skillops.core.db import Database
from skillops.core.exceptions import StorageError
from skillops.core.logging_config import get_logger

logger = get_logger(__name__)


class OlapStore:
    """
    Purpose: DuckDB analytical warehouse (OLAP layer) holding star-schema dims/facts and offline Parquet feature snapshots.
    Inputs: path (Path) to the DuckDB file.
    Outputs: OlapStore with lock-retry connections, star-schema refresh, and offline feature queries.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[duckdb.DuckDBPyConnection]:
        """
        Purpose: Open a short-lived DuckDB connection with bounded retry backoff to handle concurrent container reads/writes.
        Inputs: None.
        Outputs: Iterator[duckdb.DuckDBPyConnection]; raises StorageError if lock persists.
        """
        last_exc: Exception | None = None
        conn: duckdb.DuckDBPyConnection | None = None
        for attempt in range(10):
            try:
                conn = duckdb.connect(str(self.path))
                break
            except duckdb.IOException as exc:
                last_exc = exc
                logger.warning("DuckDB lock contention on %s (attempt %d/10): %s", self.path, attempt + 1, exc)
                time.sleep(0.15 * (attempt + 1))
        if conn is None:
            logger.error("Exhausted DuckDB connection retries on %s: %s", self.path, last_exc)
            raise StorageError(f"Could not open DuckDB at {self.path}: {last_exc}") from last_exc
        try:
            yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        """
        Purpose: Ensure the offline_features analytical table exists in DuckDB.
        Inputs: None.
        Outputs: None.
        """
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS offline_features (
                    employee_id VARCHAR,
                    as_of VARCHAR,
                    feature_name VARCHAR,
                    feature_version VARCHAR,
                    value_json VARCHAR,
                    computed_at VARCHAR
                )
                """
            )

    def _replace(self, conn: duckdb.DuckDBPyConnection, table: str, frame: pd.DataFrame) -> None:
        conn.register("_frame", frame)
        conn.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM _frame")
        conn.unregister("_frame")

    def refresh(self, db: Database) -> dict[str, int]:
        """
        Purpose: Rebuild all 7 OLAP dimension and fact tables deterministically from conformed Silver/OLTP SQLite tables.
        Inputs: db (Database) source SQLite database.
        Outputs: dict[str, int] row counts per refreshed OLAP table.
        """
        frames = {
            "dim_employee": db.query_df(
                """
                SELECT employee_id, full_name, department, job_family, job_level, location,
                       current_role_id, manager_id, shift_pattern_id
                FROM employees
                """
            ),
            "dim_module": db.query_df(
                "SELECT module_id, title, provider, duration_hours, level, track, version, status FROM learning_modules"
            ),
            "dim_rubric": db.query_df(
                "SELECT rubric_id, module_id, version, task_type, pass_threshold, reviewer_role, status FROM rubric_templates"
            ),
            "fact_plan_module": db.query_df(
                """
                SELECT pm.plan_id, p.employee_id, p.track, p.plan_version, p.status AS plan_status,
                       pm.module_id, pm.sequence_no, pm.planned_start, pm.planned_end,
                       pm.planned_hours, pm.rubric_id, pm.reviewer_role, pm.status AS module_status
                FROM plan_modules pm JOIN plans p ON p.plan_id = pm.plan_id
                """
            ),
            "fact_evaluation": db.query_df(
                """
                SELECT evaluation_id, plan_id, module_id, rubric_id, reviewer_role, scheduled_at,
                       completed_at, total_score, passed, status
                FROM evaluations
                """
            ),
            "fact_quality_gate": db.query_df(
                "SELECT result_id, entity_type, source_record_id, status, failed_gate_ids_json, reason_codes_json, detected_at FROM quality_results"
            ),
            "fact_schedule_change": db.query_df(
                "SELECT timeline_id, plan_id, version, reason_code, effective_from, approval_status, created_at FROM timeline_versions"
            ),
        }
        counts: dict[str, int] = {}
        with self.connect() as conn:
            for table, frame in frames.items():
                self._replace(conn, table, frame)
                counts[table] = int(len(frame))
        logger.info("Refreshed DuckDB OLAP tables: %s", counts)
        return counts

    def replace_offline_features(self, rows: list[dict[str, Any]]) -> None:
        """
        Purpose: Atomically replace the DuckDB offline_features table with newly materialized point-in-time feature rows.
        Inputs: rows (list[dict[str, Any]]) serialized feature snapshot records.
        Outputs: None.
        """
        frame = pd.DataFrame(rows)
        with self.connect() as conn:
            conn.execute("DELETE FROM offline_features")
            if frame.empty:
                return
            conn.register("_features", frame)
            conn.execute(
                """
                INSERT INTO offline_features
                SELECT employee_id, as_of, feature_name, feature_version, value_json, computed_at
                FROM _features
                """
            )
            conn.unregister("_features")

    def export_offline_parquet(self, path: Path) -> None:
        """
        Purpose: Export the offline_features table from DuckDB to a Parquet snapshot file.
        Inputs: path (Path) destination Parquet file path.
        Outputs: None (writes Parquet file to disk).
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute(f"COPY offline_features TO '{path.as_posix()}' (FORMAT PARQUET)")
        logger.debug("Exported offline features Parquet snapshot to %s", path)

    def offline_features(self, employee_id: str, as_of: str) -> dict[str, Any]:
        """
        Purpose: Retrieve offline point-in-time features for an employee as of a given ISO date string.
        Inputs: employee_id (str), as_of (str ISO YYYY-MM-DD).
        Outputs: dict[str, Any] mapping feature_name to decoded value.
        """
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT feature_name, value_json
                FROM offline_features
                WHERE employee_id=? AND as_of=?
                ORDER BY feature_name
                """,
                [employee_id, as_of],
            ).fetchall()
        return {row[0]: json.loads(row[1]) for row in rows}

    def query_df(self, sql: str) -> pd.DataFrame:
        """
        Purpose: Execute an ad-hoc analytical SQL query against DuckDB and return a DataFrame.
        Inputs: sql (str).
        Outputs: pd.DataFrame.
        """
        with self.connect() as conn:
            return conn.execute(sql).fetchdf()

    def summary(self) -> dict[str, int]:
        """
        Purpose: Report row counts across all 7 OLAP star-schema tables for observability and version manifests.
        Inputs: None.
        Outputs: dict[str, int] mapping OLAP table name to row count (0 if table not yet populated).
        """
        with self.connect() as conn:
            tables = [
                "dim_employee",
                "dim_module",
                "dim_rubric",
                "fact_plan_module",
                "fact_evaluation",
                "fact_quality_gate",
                "fact_schedule_change",
            ]
            result: dict[str, int] = {}
            for table in tables:
                try:
                    result[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                except Exception as exc:
                    logger.debug("OLAP table %s not yet available: %s", table, exc)
                    result[table] = 0
            return result
