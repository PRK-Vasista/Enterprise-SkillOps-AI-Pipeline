from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

from skillops.core.exceptions import StorageError
from skillops.core.logging_config import get_logger
from skillops.core.schema import SCHEMA_STATEMENTS
from skillops.core.utils import json_dumps, json_loads

logger = get_logger(__name__)


def to_db_value(value: Any) -> Any:
    """
    Purpose: Normalize Python objects (dict, list, bool, date/datetime) into SQLite-compatible scalar values.
    Inputs: value (Any).
    Outputs: SQLite-bindable primitive (str, int, float, or None).
    """
    if isinstance(value, (dict, list, tuple)):
        return json_dumps(value)
    if isinstance(value, bool):
        return int(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def from_db_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """
    Purpose: Convert a sqlite3.Row object into a plain Python dictionary.
    Inputs: row (sqlite3.Row | None).
    Outputs: dict[str, Any] | None.
    """
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


class Database:
    """
    Purpose: Thread-safe SQLite wrapper using WAL mode and short-lived connections for Silver and OLTP tables.
    Inputs: path (Path) to the SQLite database file.
    Outputs: Database instance with initialized schema and CRUD/query helpers.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """
        Purpose: Yield a transactional SQLite connection with automatic commit on success and rollback on error.
        Inputs: None.
        Outputs: Iterator[sqlite3.Connection]; logs and re-raises SQLite failures cleanly.
        """
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=OFF")
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            logger.exception("SQLite transaction error on %s: %s", self.path, exc)
            raise StorageError(f"SQLite operation failed: {exc}") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        """
        Purpose: Enable WAL journaling once and ensure all Silver/OLTP schema tables and indexes exist.
        Inputs: None.
        Outputs: None.
        """
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            for statement in SCHEMA_STATEMENTS:
                conn.execute(statement)

    def execute(self, sql: str, params: tuple | list | dict = ()) -> None:
        """
        Purpose: Execute a single parameterized DDL or DML statement inside a transaction.
        Inputs: sql (str), params (tuple | list | dict).
        Outputs: None.
        """
        with self.connect() as conn:
            conn.execute(sql, params)

    def executemany(self, sql: str, rows: list[tuple] | list[dict]) -> None:
        """
        Purpose: Execute a parameterized SQL statement in batch over multiple row payloads.
        Inputs: sql (str), rows (list[tuple] | list[dict]).
        Outputs: None.
        """
        with self.connect() as conn:
            conn.executemany(sql, rows)

    def insert(self, table: str, row: dict[str, Any], replace: bool = True) -> None:
        """
        Purpose: Insert or replace a single row dictionary into a target SQLite table.
        Inputs: table (str), row (dict[str, Any]), replace (bool).
        Outputs: None.
        """
        columns = list(row.keys())
        placeholders = ", ".join("?" for _ in columns)
        verb = "INSERT OR REPLACE" if replace else "INSERT"
        sql = f"{verb} INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        values = [to_db_value(row[column]) for column in columns]
        self.execute(sql, values)

    def upsert(self, table: str, row: dict[str, Any], keys: list[str]) -> None:
        """
        Purpose: Insert a row or update non-key columns on primary/unique key conflict.
        Inputs: table (str), row (dict[str, Any]), keys (list[str] conflict column names).
        Outputs: None.
        """
        columns = list(row.keys())
        placeholders = ", ".join("?" for _ in columns)
        updates = ", ".join(f"{column}=excluded.{column}" for column in columns if column not in keys)
        conflict = ", ".join(keys)
        sql = (
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders}) "
            f"ON CONFLICT({conflict}) DO UPDATE SET {updates}"
        )
        values = [to_db_value(row[column]) for column in columns]
        self.execute(sql, values)

    def query(self, sql: str, params: tuple | list | dict = ()) -> list[dict[str, Any]]:
        """
        Purpose: Run a parameterized SELECT query and return all rows as dictionaries.
        Inputs: sql (str), params (tuple | list | dict).
        Outputs: list[dict[str, Any]].
        """
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def query_one(self, sql: str, params: tuple | list | dict = ()) -> dict[str, Any] | None:
        """
        Purpose: Run a parameterized SELECT query and return the first matching row or None.
        Inputs: sql (str), params (tuple | list | dict).
        Outputs: dict[str, Any] | None.
        """
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def query_df(self, sql: str, params: tuple | list | dict = ()) -> pd.DataFrame:
        """
        Purpose: Run a parameterized SELECT query and return results as a Pandas DataFrame.
        Inputs: sql (str), params (tuple | list | dict).
        Outputs: pd.DataFrame.
        """
        with self.connect() as conn:
            return pd.read_sql_query(sql, conn, params=params)

    def count(self, table: str, where: str = "", params: tuple | list = ()) -> int:
        """
        Purpose: Count matching rows in a SQLite table with an optional WHERE filter.
        Inputs: table (str), where (str), params (tuple | list).
        Outputs: int row count.
        """
        sql = f"SELECT COUNT(*) AS count FROM {table}"
        if where:
            sql += f" WHERE {where}"
        row = self.query_one(sql, params)
        return int(row["count"]) if row else 0

    def get_json(self, table: str, id_column: str, record_id: str, json_column: str, default: Any = None) -> Any:
        """
        Purpose: Fetch and JSON-decode a single column from a record identified by primary key.
        Inputs: table (str), id_column (str), record_id (str), json_column (str), default (Any).
        Outputs: Decoded JSON object or default.
        """
        row = self.query_one(f"SELECT {json_column} FROM {table} WHERE {id_column}=?", (record_id,))
        if not row:
            return default
        return json_loads(row[json_column], default)

    def table_names(self) -> list[str]:
        """
        Purpose: List all user-defined SQLite tables in alphabetical order.
        Inputs: None.
        Outputs: list[str] table names.
        """
        rows = self.query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [row["name"] for row in rows]

    def row_counts(self) -> dict[str, int]:
        """
        Purpose: Compute row counts across all tables for dataset manifests and observability dashboards.
        Inputs: None.
        Outputs: dict[str, int] mapping table name to row count.
        """
        return {table: self.count(table) for table in self.table_names()}

    def clear_all(self) -> None:
        """
        Purpose: Truncate all user-defined tables prior to a clean synthetic reseed.
        Inputs: None.
        Outputs: None.
        """
        logger.info("Clearing all runtime tables in %s", self.path)
        with self.connect() as conn:
            for table in self.table_names():
                if table.startswith("sqlite_"):
                    continue
                conn.execute(f"DELETE FROM {table}")
