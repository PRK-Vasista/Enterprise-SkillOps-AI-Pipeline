from __future__ import annotations

from typing import Any

from skillops.core.db import Database
from skillops.core.exceptions import ValidationError
from skillops.core.utils import json_loads


def active_rubric(db: Database, module_id: str) -> dict[str, Any] | None:
    """
    Purpose: Retrieve the latest active evaluation rubric template for a learning module.
    Inputs: db (Database), module_id (str).
    Outputs: dict[str, Any] | None rubric template row.
    """
    return db.query_one(
        """
        SELECT * FROM rubric_templates
        WHERE module_id=? AND status='active'
        ORDER BY effective_from DESC, version DESC LIMIT 1
        """,
        (module_id,),
    )


def rubric_with_criteria(db: Database, rubric_id: str) -> dict[str, Any] | None:
    """
    Purpose: Load a rubric template together with its ordered evaluation criteria and required evidence list.
    Inputs: db (Database), rubric_id (str).
    Outputs: dict[str, Any] | None hydrated rubric dictionary.
    """
    rubric = db.query_one("SELECT * FROM rubric_templates WHERE rubric_id=?", (rubric_id,))
    if not rubric:
        return None
    criteria = db.query(
        "SELECT * FROM rubric_criteria WHERE rubric_id=? ORDER BY criterion_id",
        (rubric_id,),
    )
    rubric["criteria"] = criteria
    rubric["evidence_required"] = json_loads(rubric.pop("evidence_required_json"), [])
    return rubric


def score_evaluation(db: Database, rubric_id: str, scores: dict[str, float]) -> dict[str, Any]:
    """
    Purpose: Compute weighted normalized score (0-1) and pass/fail result against a rubric's criteria and threshold.
    Inputs: db (Database), rubric_id (str), scores (dict[str, float] criterion_id -> 1..5 rating).
    Outputs: dict[str, Any] with total_score, pass_threshold, passed flag, and criteria; raises ValidationError on invalid scores.
    """
    rubric = rubric_with_criteria(db, rubric_id)
    if not rubric:
        raise ValidationError(f"Unknown rubric: {rubric_id}")
    total = 0.0
    missing: list[str] = []
    for criterion in rubric["criteria"]:
        criterion_id = criterion["criterion_id"]
        if criterion_id not in scores:
            missing.append(criterion_id)
            continue
        score = float(scores[criterion_id])
        if not (1.0 <= score <= 5.0):
            raise ValidationError(f"Score for {criterion_id} must be between 1 and 5")
        total += float(criterion["weight"]) * (score / 5.0)
    if missing:
        raise ValidationError(f"Missing rubric scores: {', '.join(missing)}")
    passed = total >= float(rubric["pass_threshold"])
    return {
        "rubric_id": rubric_id,
        "total_score": round(total, 4),
        "pass_threshold": float(rubric["pass_threshold"]),
        "passed": passed,
        "criteria": rubric["criteria"],
    }
