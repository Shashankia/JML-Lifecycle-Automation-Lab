from datetime import datetime, timezone

from app.extensions import db
from app.models import Employee, JmlRequest
from app.services.access_service import compute_access_diff, get_default_package
from app.services.audit_service import log_event
from app.services.deprovisioning_engine import revoke_applications
from app.services.provisioning_engine import grant_applications


class MoverError(Exception):
    pass


OPEN_STATUSES = ("pending_approval", "approved", "in_progress")


def create_mover_request(
    *,
    actor,
    employee_id,
    to_department_id,
    to_job_role_id,
    reason=None,
    effective_date=None,
    assigned_approver_user_id=None,
):
    employee = Employee.query.get(employee_id)
    if not employee:
        raise MoverError("Employee not found")
    if employee.employment_status != "active":
        raise MoverError("Only active employees can be moved")

    conflict = JmlRequest.query.filter(
        JmlRequest.employee_id == employee_id,
        JmlRequest.status.in_(OPEN_STATUSES),
    ).first()
    if conflict:
        raise MoverError(f"Employee already has open request #{conflict.id}")

    if (
        to_department_id == employee.department_id
        and to_job_role_id == employee.job_role_id
    ):
        raise MoverError("Mover requires a department and/or job role change")

    old_map = get_default_package(employee.department_id, employee.job_role_id)
    new_map = get_default_package(to_department_id, to_job_role_id)
    if not new_map:
        raise MoverError("No default access package mapped for target department/role")

    req = JmlRequest(
        request_type="mover",
        status="pending_approval",
        employee_id=employee.id,
        requested_by_user_id=actor.id,
        assigned_approver_user_id=assigned_approver_user_id,
        effective_date=effective_date,
        reason=reason,
        mover_from_department_id=employee.department_id,
        mover_to_department_id=to_department_id,
        mover_from_job_role_id=employee.job_role_id,
        mover_to_job_role_id=to_job_role_id,
    )
    db.session.add(req)
    db.session.commit()

    diff = compute_access_diff(
        old_map.access_package_id if old_map else None,
        new_map.access_package_id,
    )
    log_event(
        "MOVER_REQUEST_CREATED",
        "jml_request",
        req.id,
        {
            "employee_id": employee.id,
            "revoke": diff["revoke"],
            "grant": diff["grant"],
            "keep": diff["keep"],
        },
    )
    return req


def preview_mover_diff(jml_request) -> dict:
    old_pkg = get_default_package(
        jml_request.mover_from_department_id,
        jml_request.mover_from_job_role_id,
    )
    new_pkg = get_default_package(
        jml_request.mover_to_department_id,
        jml_request.mover_to_job_role_id,
    )
    return compute_access_diff(
        old_pkg.access_package_id if old_pkg else None,
        new_pkg.access_package_id if new_pkg else None,
    )


def execute_mover(jml_request) -> bool:
    jml_request.status = "in_progress"
    db.session.commit()

    employee = Employee.query.get(jml_request.employee_id)
    account = employee.identity_account if employee else None
    if not employee or not account:
        jml_request.status = "failed"
        db.session.commit()
        log_event(
            "MOVER_FAILED",
            "jml_request",
            jml_request.id,
            {"reason": "missing_identity"},
            outcome="failure",
        )
        return False

    diff = preview_mover_diff(jml_request)

    # Revoke first (anti access-creep), then update org, then grant.
    ok = revoke_applications(jml_request, account, diff["revoke"])

    employee.department_id = jml_request.mover_to_department_id
    employee.job_role_id = jml_request.mover_to_job_role_id
    db.session.flush()

    grant_map = {
        app_id: diff["new_map"][app_id]
        for app_id in diff["grant"]
    }
    ok = grant_applications(jml_request, account, grant_map) and ok

    jml_request.status = "completed" if ok else "failed"
    jml_request.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    log_event(
        "MOVER_COMPLETED" if ok else "MOVER_FAILED",
        "jml_request",
        jml_request.id,
        {"employee_id": employee.id, "diff": {
            "revoke": diff["revoke"],
            "grant": diff["grant"],
            "keep": diff["keep"],
        }},
        outcome="success" if ok else "failure",
    )
    return ok
