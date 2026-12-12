from __future__ import annotations

from typing import Any


class PlatformError(Exception):
    """
    Purpose: Base domain exception carrying an HTTP status code, machine-readable error code, and structured context.
    Inputs: message (str), error_code (str), status_code (int), details (dict[str, Any] | None).
    Outputs: PlatformError instance serializable into standardized API error responses.
    """

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "PLATFORM_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}

    def to_dict(self, correlation_id: str | None = None) -> dict[str, Any]:
        """
        Purpose: Serialize the exception into a safe, client-facing error dictionary without stack traces.
        Inputs: correlation_id (str | None) for tracing server logs.
        Outputs: dict[str, Any] with detail, error_code, correlation_id, and optional details.
        """
        payload: dict[str, Any] = {
            "detail": self.message,
            "error_code": self.error_code,
        }
        if correlation_id:
            payload["correlation_id"] = correlation_id
        if self.details:
            payload["details"] = self.details
        return payload


class ValidationError(PlatformError, ValueError):
    """
    Purpose: Raised when domain inputs, rubric scores, dates, or schemas fail validation checks.
    Inputs: message (str), details (dict[str, Any] | None).
    Outputs: ValidationError (HTTP 400; also compatible with standard ValueError).
    """

    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        PlatformError.__init__(
            self,
            message,
            error_code="VALIDATION_ERROR",
            status_code=400,
            details=details,
        )


class AuthorizationError(PlatformError, PermissionError):
    """
    Purpose: Raised when an actor's RBAC role or scope prohibits accessing or mutating a resource.
    Inputs: message (str), details (dict[str, Any] | None).
    Outputs: AuthorizationError (HTTP 403; also compatible with standard PermissionError).
    """

    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        PlatformError.__init__(
            self,
            message,
            error_code="AUTHORIZATION_ERROR",
            status_code=403,
            details=details,
        )


class ResourceNotFoundError(PlatformError):
    """
    Purpose: Raised when a requested employee, plan, timeline, rubric, or snapshot does not exist.
    Inputs: message (str), details (dict[str, Any] | None).
    Outputs: ResourceNotFoundError (HTTP 404).
    """

    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(
            message,
            error_code="NOT_FOUND",
            status_code=404,
            details=details,
        )


class StorageError(PlatformError):
    """
    Purpose: Raised when SQLite, DuckDB, Bronze JSON, or ChromaDB storage operations fail unexpectedly.
    Inputs: message (str), details (dict[str, Any] | None).
    Outputs: StorageError (HTTP 503).
    """

    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(
            message,
            error_code="STORAGE_ERROR",
            status_code=503,
            details=details,
        )


class PipelineExecutionError(PlatformError, RuntimeError):
    """
    Purpose: Raised when an orchestrated pipeline stage fails after logging stage diagnostics.
    Inputs: stage (str), message (str), run_id (str | None).
    Outputs: PipelineExecutionError (HTTP 500; also compatible with RuntimeError).
    """

    def __init__(self, stage: str, message: str, *, run_id: str | None = None):
        PlatformError.__init__(
            self,
            f"Pipeline stage {stage} failed: {message}",
            error_code="PIPELINE_STAGE_ERROR",
            status_code=500,
            details={"stage": stage, "run_id": run_id},
        )

