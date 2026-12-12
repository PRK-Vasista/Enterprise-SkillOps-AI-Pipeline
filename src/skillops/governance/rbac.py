from __future__ import annotations

from typing import Any

from skillops.core.db import Database
from skillops.core.exceptions import AuthorizationError, ValidationError
from skillops.core.logging_config import get_logger
from skillops.core.settings import Settings
from skillops.core.utils import mask_phone

logger = get_logger(__name__)

ROLE_ALIASES = {
    "l_and_d": "lnd_partner",
    "lnd": "lnd_partner",
    "lnd_partner": "lnd_partner",
    "admin": "administrator",
    "administrator": "administrator",
    "data_steward": "data_steward",
    "auditor": "auditor",
    "hr": "hr",
    "sme": "sme",
    "manager": "manager",
    "employee": "employee",
}


def mask_email(value: str | None) -> str | None:
    """
    Purpose: Redact the local part of an email address while preserving the first character and domain.
    Inputs: value (str | None) email string.
    Outputs: str | None masked email (e.g. 'a***@example.com').
    """
    if not value or "@" not in value:
        return value
    local, domain = value.split("@", 1)
    return f"{local[:1]}***@{domain}"


class RBACService:
    """
    Purpose: Enforce 8-role Role-Based Access Control (RBAC), scope checks (own/team/all), and field-level PII masking.
    Inputs: db (Database), settings (Settings loading config/roles.yaml).
    Outputs: RBACService governing API, UI, quarantine, plan, and audit visibility.
    """

    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.settings = settings
        self.roles = settings.load_yaml("roles.yaml").get("roles", {})

    def normalize_role(self, role: str) -> str:
        """
        Purpose: Map role aliases (e.g. 'lnd', 'admin') to canonical role identifiers in roles.yaml.
        Inputs: role (str).
        Outputs: str normalized role key.
        """
        return ROLE_ALIASES.get((role or "").lower(), (role or "").lower())

    def permissions(self, role: str) -> dict[str, Any]:
        """
        Purpose: Fetch the permission dictionary configured for a role.
        Inputs: role (str).
        Outputs: dict[str, Any] permission flags (True, False, or 'masked').
        """
        return self.roles.get(self.normalize_role(role), {})

    def can(self, role: str, permission: str) -> bool:
        """
        Purpose: Evaluate whether a role holds a specific permission flag (truthy or 'masked').
        Inputs: role (str), permission (str).
        Outputs: bool.
        """
        return bool(self.permissions(role).get(permission, False))

    def is_masked(self, role: str, permission: str) -> bool:
        """
        Purpose: Check whether a role's access to a domain requires field-level masking.
        Inputs: role (str), permission (str).
        Outputs: bool True when permission value is explicitly 'masked'.
        """
        return self.permissions(role).get(permission) == "masked"

    def authorize(self, role: str, permission: str) -> None:
        """
        Purpose: Guard an operation by raising AuthorizationError if the role lacks the required permission.
        Inputs: role (str), permission (str).
        Outputs: None (raises AuthorizationError on denial and logs a warning).
        """
        if not self.can(role, permission):
            logger.warning("RBAC denied: role=%s permission=%s", role, permission, extra={"actor_role": role})
            raise AuthorizationError(f"Role {role} cannot perform {permission}")

    def _employee_row(self, employee_id: str) -> dict[str, Any] | None:
        return self.db.query_one("SELECT * FROM employees WHERE employee_id=?", (employee_id,))

    def can_view_employee(self, role: str, requester_id: str, employee_id: str) -> bool:
        """
        Purpose: Determine whether a requester is allowed to view a given employee record (self, direct report, or privileged role).
        Inputs: role (str), requester_id (str), employee_id (str).
        Outputs: bool.
        """
        normalized = self.normalize_role(role)
        if normalized in {"hr", "lnd_partner", "auditor", "administrator"}:
            return True
        if normalized == "manager":
            if requester_id == employee_id:
                return True
            employee = self._employee_row(employee_id)
            return bool(employee and employee.get("manager_id") == requester_id)
        return requester_id == employee_id and self.can(normalized, "can_view_own")

    def employee_view(self, employee_id: str, role: str, requester_id: str) -> dict[str, Any]:
        """
        Purpose: Return an employee profile filtered and PII-masked according to the requester's role.
        Inputs: employee_id (str), role (str), requester_id (str).
        Outputs: dict[str, Any] authorized employee view; raises AuthorizationError or ValidationError.
        """
        if not self.can_view_employee(role, requester_id, employee_id):
            logger.warning(
                "RBAC denied employee view: requester=%s role=%s target=%s",
                requester_id,
                role,
                employee_id,
                extra={"actor_id": requester_id, "actor_role": role},
            )
            raise AuthorizationError(f"Role {role} cannot view employee {employee_id}")
        employee = self._employee_row(employee_id)
        if not employee:
            raise ValidationError(f"Unknown employee: {employee_id}")
        normalized = self.normalize_role(role)
        if not self.can(normalized, "can_view_raw_pii") and requester_id != employee_id:
            for field in ("work_email", "email"):
                if field in employee:
                    employee[field] = mask_email(employee[field])
            for field in ("phone", "date_of_birth"):
                if field in employee:
                    employee[field] = mask_phone(employee[field]) if field == "phone" else "***"
        return employee

    def can_view_plan(self, role: str, requester_id: str, plan: dict[str, Any]) -> bool:
        """
        Purpose: Determine whether a requester is authorized to view a specific learning plan.
        Inputs: role (str), requester_id (str), plan (dict[str, Any]).
        Outputs: bool.
        """
        normalized = self.normalize_role(role)
        if normalized in {"hr", "lnd_partner", "auditor", "administrator"}:
            return True
        employee_id = plan.get("employee_id")
        if normalized == "manager":
            if requester_id == employee_id:
                return True
            employee = self._employee_row(employee_id)
            return bool(employee and employee.get("manager_id") == requester_id)
        return requester_id == employee_id

    def plan_view(self, plan: dict[str, Any], role: str, requester_id: str) -> dict[str, Any]:
        """
        Purpose: Return an authorized learning plan view with confidential notes masked when required by role.
        Inputs: plan (dict[str, Any]), role (str), requester_id (str).
        Outputs: dict[str, Any] filtered plan payload; raises AuthorizationError on denial.
        """
        if not self.can_view_plan(role, requester_id, plan):
            logger.warning(
                "RBAC denied plan view: requester=%s role=%s plan=%s",
                requester_id,
                role,
                plan.get("plan_id"),
                extra={"actor_id": requester_id, "actor_role": role},
            )
            raise AuthorizationError(f"Role {role} cannot view plan {plan.get('plan_id')}")
        normalized = self.normalize_role(role)
        view = dict(plan)
        if self.is_masked(normalized, "can_view_interview_notes"):
            for key in ("interview_notes", "promotion_committee_notes"):
                if key in view:
                    view[key] = "[masked]"
        return view

    def quarantine_view(self, record: dict[str, Any], role: str) -> dict[str, Any]:
        """
        Purpose: Return a quarantine record with raw PII payloads stripped unless the role permits raw PII access.
        Inputs: record (dict[str, Any]), role (str).
        Outputs: dict[str, Any] masked or full quarantine record.
        """
        self.authorize(role, "can_view_quarantine")
        normalized = self.normalize_role(role)
        view = dict(record)
        if not self.can(normalized, "can_view_raw_pii"):
            view.pop("raw_payload_json", None)
            view["raw_payload"] = "[masked: raw PII withheld]"
        return view

    def audit_view(self, event: dict[str, Any], role: str) -> dict[str, Any]:
        """
        Purpose: Return an audit trail event with detail/snapshot fields masked when role has masked audit visibility.
        Inputs: event (dict[str, Any]), role (str).
        Outputs: dict[str, Any] role-filtered audit event.
        """
        self.authorize(role, "can_view_audit")
        normalized = self.normalize_role(role)
        view = dict(event)
        if self.is_masked(normalized, "can_view_audit"):
            for key in ("details_json", "before_json", "after_json"):
                if key in view:
                    view[key] = "[masked]"
        return view
