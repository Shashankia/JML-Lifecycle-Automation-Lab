from datetime import datetime, timezone

from app.extensions import db
from app.models import (
    Application,
    Employee,
    IdentityAccount,
    IdentityEntitlement,
    ProvisioningTask,
)
from app.services.access_service import get_default_package, package_application_map
from app.services.audit_service import log_event


def _start_task(jml_request_id, task_type, application_id=None) -> ProvisioningTask:
    task = ProvisioningTask(
        jml_request_id=jml_request_id,
        task_type=task_type,
        target_application_id=application_id,
        status="running",
        started_at=datetime.now(timezone.utc),
        attempt_count=1,
    )
    db.session.add(task)
    db.session.flush()
    return task


def _finish_task(task: ProvisioningTask, status: str, message: str):
    task.status = status
    task.message = message
    task.finished_at = datetime.now(timezone.utc)


def _username_for(employee: Employee) -> str:
    base = employee.work_email.split("@")[0].lower()
    return base.replace(" ", ".")


def run_joiner_provisioning(jml_request) -> bool:
    employee = Employee.query.get(jml_request.employee_id)
    if not employee:
        jml_request.status = "failed"
        db.session.commit()
        return False

    mapping = get_default_package(employee.department_id, employee.job_role_id)
    if not mapping:
        task = _start_task(jml_request.id, "create_account")
        _finish_task(task, "failed", "No access package mapping for department/role")
        jml_request.status = "failed"
        db.session.commit()
        log_event(
            "JOINER_FAILED",
            "jml_request",
            jml_request.id,
            {"reason": "missing_access_package"},
            outcome="failure",
        )
        return False

    # Create account
    task = _start_task(jml_request.id, "create_account")
    account = IdentityAccount.query.filter_by(employee_id=employee.id).first()
    if account is None:
        account = IdentityAccount(
            employee_id=employee.id,
            username=_username_for(employee),
            display_name=employee.full_name,
            account_status="active",
            last_provisioned_at=datetime.now(timezone.utc),
        )
        db.session.add(account)
        db.session.flush()
        _finish_task(task, "success", f"Created account {account.username}")
    else:
        account.account_status = "active"
        account.last_provisioned_at = datetime.now(timezone.utc)
        _finish_task(task, "success", f"Reactivated account {account.username}")

    employee.employment_status = "active"
    db.session.flush()

    grants = package_application_map(mapping.access_package_id)
    all_ok = True
    for app_id, level in grants.items():
        app = Application.query.get(app_id)
        grant_task = _start_task(jml_request.id, "grant_entitlement", app_id)
        existing = IdentityEntitlement.query.filter_by(
            identity_account_id=account.id,
            application_id=app_id,
            status="active",
        ).first()
        if existing:
            _finish_task(grant_task, "skipped", f"Already has {app.code}")
            continue
        # Revive revoked entitlement or create new
        revoked = IdentityEntitlement.query.filter_by(
            identity_account_id=account.id,
            application_id=app_id,
            status="revoked",
        ).first()
        if revoked:
            revoked.status = "active"
            revoked.access_level = level
            revoked.revoked_at = None
            revoked.granted_at = datetime.now(timezone.utc)
            revoked.source_request_id = jml_request.id
        else:
            db.session.add(
                IdentityEntitlement(
                    identity_account_id=account.id,
                    application_id=app_id,
                    access_level=level,
                    status="active",
                    source_request_id=jml_request.id,
                )
            )
        _finish_task(grant_task, "success", f"Granted {app.code} ({level})")
        log_event(
            "ENTITLEMENT_GRANTED",
            "identity_entitlement",
            account.id,
            {"application": app.code, "request_id": jml_request.id},
        )

    jml_request.status = "completed" if all_ok else "failed"
    jml_request.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    log_event(
        "JOINER_COMPLETED" if all_ok else "JOINER_FAILED",
        "jml_request",
        jml_request.id,
        {"employee_id": employee.id},
        outcome="success" if all_ok else "failure",
    )
    return all_ok


def grant_applications(jml_request, account: IdentityAccount, app_levels: dict) -> bool:
    ok = True
    for app_id, level in app_levels.items():
        app = Application.query.get(app_id)
        task = _start_task(jml_request.id, "grant_entitlement", app_id)
        if account.account_status == "disabled":
            _finish_task(task, "failed", "Cannot grant to disabled account")
            ok = False
            continue
        existing = IdentityEntitlement.query.filter_by(
            identity_account_id=account.id,
            application_id=app_id,
            status="active",
        ).first()
        if existing:
            _finish_task(task, "skipped", f"Already has {app.code}")
            continue
        revoked = IdentityEntitlement.query.filter_by(
            identity_account_id=account.id,
            application_id=app_id,
            status="revoked",
        ).first()
        if revoked:
            revoked.status = "active"
            revoked.access_level = level
            revoked.revoked_at = None
            revoked.granted_at = datetime.now(timezone.utc)
            revoked.source_request_id = jml_request.id
        else:
            db.session.add(
                IdentityEntitlement(
                    identity_account_id=account.id,
                    application_id=app_id,
                    access_level=level,
                    status="active",
                    source_request_id=jml_request.id,
                )
            )
        _finish_task(task, "success", f"Granted {app.code}")
        log_event(
            "ENTITLEMENT_GRANTED",
            "identity_entitlement",
            account.id,
            {"application": app.code, "request_id": jml_request.id},
        )
    return ok
