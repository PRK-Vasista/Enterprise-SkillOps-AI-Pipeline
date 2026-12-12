from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient

from ld_platform.exceptions import (
    AuthorizationError,
    PipelineExecutionError,
    ResourceNotFoundError,
    StorageError,
    ValidationError,
)
from ld_platform.logging_config import PIIRedactingFilter, StructuredFormatter, configure_logging, get_logger


def test_pii_redacting_filter_scrubs_sensitive_values():
    filt = PIIRedactingFilter()
    formatter = StructuredFormatter()
    record = logging.LogRecord(
        name="ld_platform.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="User email=%s phone=%s pan=%s aadhaar=%s",
        args=("aarav.sharma@example.com", "+91-9876543210", "ABCDE1234F", "1234 5678 9012"),
        exc_info=None,
    )
    assert filt.filter(record) is True
    rendered = formatter.format(record)
    assert "aarav.sharma@example.com" not in rendered
    assert "9876543210" not in rendered
    assert "ABCDE1234F" not in rendered
    assert "1234 5678 9012" not in rendered
    assert "[EMAIL]" in rendered
    assert "[PHONE]" in rendered
    assert "[PAN]" in rendered
    assert "[AADHAAR]" in rendered


def test_configure_logging_writes_redacted_file(tmp_path: Path):
    log_dir = tmp_path / "logs"
    configure_logging(log_level="INFO", log_dir=log_dir)
    logger = get_logger("ld_platform.test_file")
    logger.info("Contact test.user@company.org or 9812345678", extra={"correlation_id": "CORR-TEST-1"})
    for handler in logging.getLogger("ld_platform").handlers:
        handler.flush()
    log_file = log_dir / "platform.log"
    assert log_file.exists()
    content = log_file.read_text(encoding="utf-8")
    assert "CORR-TEST-1" in content
    assert "test.user@company.org" not in content
    assert "9812345678" not in content
    assert "[EMAIL]" in content
    assert "[PHONE]" in content


def test_domain_exceptions_and_serialization():
    val = ValidationError("Invalid score", details={"field": "score"})
    assert isinstance(val, ValueError)
    assert val.status_code == 400
    assert val.to_dict("REQ-1") == {
        "detail": "Invalid score",
        "error_code": "VALIDATION_ERROR",
        "correlation_id": "REQ-1",
        "details": {"field": "score"},
    }

    auth = AuthorizationError("Forbidden")
    assert isinstance(auth, PermissionError)
    assert auth.status_code == 403

    missing = ResourceNotFoundError("Plan missing")
    assert missing.status_code == 404

    store = StorageError("DB locked")
    assert store.status_code == 503

    pipe = PipelineExecutionError("seed", "boom", run_id="RUN-1")
    assert isinstance(pipe, RuntimeError)
    assert pipe.status_code == 500
    assert pipe.details == {"stage": "seed", "run_id": "RUN-1"}


def test_api_attaches_correlation_id_and_handles_domain_errors(api_app):
    with TestClient(api_app) as client:
        ok = client.get("/health", headers={"X-Correlation-Id": "REQ-TRACE-42"})
        assert ok.status_code == 200
        assert ok.headers["X-Correlation-Id"] == "REQ-TRACE-42"

        forbidden = client.get(
            "/quality/quarantine",
            headers={"X-Actor-Id": "EMP-1001", "X-Actor-Role": "employee"},
        )
        assert forbidden.status_code == 403
        assert forbidden.headers.get("X-Correlation-Id")

        bad_plan = client.post(
            "/plans/PLAN-EMP-1001-ONBOARDING-v1/rollback",
            headers={"X-Actor-Id": "EMP-7001", "X-Actor-Role": "lnd_partner"},
            json={"version": 999, "comments": "nonexistent"},
        )
        assert bad_plan.status_code == 400
        body = bad_plan.json()
        assert body["error_code"] == "VALIDATION_ERROR"
        assert body["correlation_id"]
        assert bad_plan.headers.get("X-Correlation-Id") == body["correlation_id"]

