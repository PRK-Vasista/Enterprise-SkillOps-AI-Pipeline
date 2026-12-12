from __future__ import annotations

from pathlib import Path
from typing import Any

from skillops.core.exceptions import StorageError
from skillops.core.logging_config import get_logger
from skillops.core.utils import json_dumps, read_json, sha256_text, utcnow_iso, write_json

logger = get_logger(__name__)


class BronzeStore:
    """
    Purpose: Content-addressed immutable raw landing zone (Bronze layer) preserving exact source provenance.
    Inputs: root (Path) directory for Bronze JSON envelopes.
    Outputs: BronzeStore supporting idempotent write and read by URI.
    """

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        entity_type: str,
        payload: dict[str, Any],
        *,
        source_system: str = "synthetic",
        source_record_id: str | None = None,
        correlation_id: str | None = None,
    ) -> tuple[str, str]:
        """
        Purpose: Write a raw source record envelope to Bronze using its SHA-256 hash as a content-addressed filename.
        Inputs: entity_type (str), payload (dict[str, Any]), optional source_system, source_record_id, correlation_id.
        Outputs: tuple[str, str] containing (bronze_file_uri, sha256_digest).
        """
        digest = sha256_text(json_dumps(payload))
        day = utcnow_iso()[:10]
        relative = Path(entity_type) / day / f"{digest}.json"
        target = self.root / relative
        envelope = {
            "entity_type": entity_type,
            "source_system": source_system,
            "source_record_id": source_record_id,
            "correlation_id": correlation_id,
            "ingested_at": utcnow_iso(),
            "record_hash": digest,
            "payload": payload,
        }
        try:
            if not target.exists():
                write_json(target, envelope)
        except OSError as exc:
            logger.exception("Failed writing Bronze record for %s (%s): %s", entity_type, source_record_id, exc)
            raise StorageError(f"Unable to persist Bronze record: {exc}") from exc
        return str(target), digest

    def read(self, uri: str) -> dict[str, Any]:
        """
        Purpose: Read a previously landed Bronze JSON envelope from disk.
        Inputs: uri (str) filesystem path returned by write().
        Outputs: dict[str, Any] envelope contents or empty dict if not found.
        """
        try:
            return read_json(Path(uri), {})
        except Exception as exc:
            logger.warning("Failed reading Bronze record at %s: %s", uri, exc)
            raise StorageError(f"Unable to read Bronze record: {exc}") from exc
