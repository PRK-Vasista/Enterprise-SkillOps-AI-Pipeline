from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """
    Purpose: Centralized runtime settings loaded from environment variables (LD_*) or defaults.
    Inputs: Optional environment overrides (LD_DATA_DIR, LD_CONFIG_DIR, LD_LOG_LEVEL, etc.).
    Outputs: Settings instance resolving SQLite, DuckDB, ChromaDB, Bronze, and log directories.
    """

    model_config = SettingsConfigDict(env_prefix="LD_", env_file=".env", extra="ignore")

    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data" / "runtime"
    synthetic_dir: Path = PROJECT_ROOT / "data" / "synthetic"
    config_dir: Path = PROJECT_ROOT / "config"
    sqlite_filename: str = "skillops.core.db"
    duckdb_filename: str = "ld_olap.duckdb"
    chroma_dirname: str = "chroma"
    vector_collection: str = "ld_documents"
    demo_as_of: date = Field(default_factory=lambda: date(2026, 11, 1))
    demo_actor_id: str = "EMP-2001"
    demo_actor_role: str = "lnd_partner"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"

    @property
    def sqlite_path(self) -> Path:
        return self.data_dir / self.sqlite_filename

    @property
    def duckdb_path(self) -> Path:
        return self.data_dir / self.duckdb_filename

    @property
    def chroma_path(self) -> Path:
        return self.data_dir / self.chroma_dirname

    def ensure_dirs(self) -> None:
        """
        Purpose: Create all required runtime, bronze, quarantine, exports, logs, and Chroma directories if absent.
        Inputs: None.
        Outputs: None.
        """
        for path in (
            self.data_dir,
            self.data_dir / "bronze",
            self.data_dir / "quarantine",
            self.data_dir / "exports",
            self.data_dir / "logs",
            self.synthetic_dir,
            self.chroma_path,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def load_yaml(self, filename: str) -> dict:
        """
        Purpose: Load and parse a YAML policy file from the configured config directory.
        Inputs: filename (str, e.g. 'roles.yaml').
        Outputs: dict parsed YAML contents or empty dict if file does not exist.
        """
        path = self.config_dir / filename
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}


def get_settings() -> Settings:
    """
    Purpose: Instantiate Settings, ensure runtime directories exist, and return the active configuration.
    Inputs: None.
    Outputs: Settings.
    """
    settings = Settings()
    settings.ensure_dirs()
    return settings
