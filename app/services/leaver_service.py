from datetime import datetime, timezone

from app.extensions import db
from app.models import Employee, IdentityEntitlement, JmlRequest
from app.services.audit_service import log_event
from app.services.deprovisioning_engine import disable_account, revoke_all_active
from app.services.mover_service import OPEN_STATUSES


class LeaverError(Exception):
    pass


def create_leaver_request(
    *,
    actor,
    employee_id,
    last_working_day=None,
    reason=None,
    assigned_approver_user_id=None,
):
    employee = Employee.query.get(employee_id)
    if not employee:
        raise LeaverError("Employee not found")
    if employee.employment_status == "terminated":
        raise LeaverError("Employee is already terminated")

    conflict = JmlRequest.query.filter(
        JmlRequest.employee_id == employee_id,
        JmlRequest.status.in_(OPEN_STATUSES),
    ).first()
    if conflict:
        raise LeaverError(f"Employee already has open request #{conflict.id}")

    req = JmlRequest(
        request_type="leaver",
        status="pending_approval",
        employee_id=employee.id,
        requested_by_user_id=actor.id,
        assigned_approver_user_id=assigned_approver_user_id,
        effective_date=last_working_day,
        leaver_last_working_day=last_working_day,
        reason=reason,
    )
    db.session.add(req)
    db.session.commit()

    log_event(
        "LEAVER_REQUEST_CREATED",
        "jml_request",
        req.id,
        {"employee_id": employee.id},
    )
    return req


def execute_leaver(jml_request) -> bool:
    jml_request.status = "in_progress"
    db.session.commit()

    employee = Employee.query.get(jml_request.employee_id)
    account = employee.identity_account if employee else None
    if not employee or not account:
        jml_request.status = "failed"
        db.session.commit()
        log_event(
            "LEAVER_FAILED",
            "jml_request",
            jml_request.id,
            {"reason": "missing_identity"},
            outcome="failure",
        )
        return False

    ok = revoke_all_active(jml_request, account)
    ok = disable_account(jml_request, account) and ok

    employee.employment_status = "terminated"
    employee.termination_date = (
        jml_request.leaver_last_working_day
        or datetime.now(timezone.utc).date().isoformat()
    )

    remaining = IdentityEntitlement.query.filter_by(
        identity_account_id=account.id,
        status="active",
    ).count()
    if remaining:
        ok = False

    jml_request.status = "completed" if ok else "failed"
    jml_request.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    log_event(
        "LEAVER_COMPLETED" if ok else "LEAVER_FAILED",
        "jml_request",
        jml_request.id,
        {
            "employee_id": employee.id,
            "remaining_active_entitlements": remaining,
            "account_status": account.account_status,
        },
        outcome="success" if ok else "failure",
    )
    return ok
