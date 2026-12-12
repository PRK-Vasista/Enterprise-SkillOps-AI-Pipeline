from __future__ import annotations

from typing import Any

from skillops.core.db import Database
from skillops.core.logging_config import get_logger
from skillops.core.utils import json_dumps, new_id, sha256_text, utcnow_iso

logger = get_logger(__name__)


class AuditService:
    """
    Purpose: Persist and query append-only governance audit events for approvals, mutations, and quarantine actions.
    Inputs: db (Database) operational SQLite store.
    Outputs: AuditService recording hashed before/after snapshots and actor metadata.
    """

    def __init__(self, db: Database):
        self.db = db

    def record(
        self,
        *,
        actor_id: str,
        actor_role: str,
        action: str,
        entity_type: str,
        entity_id: str,
        purpose: str = "",
        outcome: str = "success",
        details: dict[str, Any] | None = None,
        before: Any = None,
        after: Any = None,
        correlation_id: str | None = None,
    ) -> str:
        """
        Purpose: Append an immutable audit event with actor attribution, correlation ID, and state hashes.
        Inputs: actor_id, actor_role, action, entity_type, entity_id, optional purpose/outcome/details/before/after/correlation_id.
        Outputs: str unique audit event_id.
        """
        event_id = new_id("AUD")
        corr_id = correlation_id or new_id("COR")
        self.db.insert(
            "audit_events",
            {
                "event_id": event_id,
                "timestamp": utcnow_iso(),
                "correlation_id": corr_id,
                "actor_id": actor_id,
                "actor_role": actor_role,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "purpose": purpose,
                "before_hash": sha256_text(json_dumps(before)) if before is not None else None,
                "after_hash": sha256_text(json_dumps(after)) if after is not None else None,
                "outcome": outcome,
                "details_json": json_dumps(details or {}),
            },
        )
        logger.debug(
            "Audit recorded action=%s entity=%s:%s outcome=%s",
            action,
            entity_type,
            entity_id,
            outcome,
            extra={"correlation_id": corr_id, "actor_id": actor_id, "actor_role": actor_role},
        )
        return event_id

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        """
        Purpose: Retrieve the most recent audit trail entries in reverse chronological order.
        Inputs: limit (int, default 100) maximum number of events to return.
        Outputs: list[dict[str, Any]] audit event records.
        """
        return self.db.query(
            "SELECT * FROM audit_events ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
