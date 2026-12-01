from datetime import datetime, timezone

from app.extensions import db
from app.models import Application, IdentityEntitlement, ProvisioningTask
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


def revoke_applications(jml_request, account, application_ids) -> bool:
    ok = True
    for app_id in application_ids:
        app = Application.query.get(app_id)
        task = _start_task(jml_request.id, "revoke_entitlement", app_id)
        entitlement = IdentityEntitlement.query.filter_by(
            identity_account_id=account.id,
            application_id=app_id,
            status="active",
        ).first()
        if not entitlement:
            _finish_task(task, "skipped", f"No active entitlement for {app.code}")
            continue
        entitlement.status = "revoked"
        entitlement.revoked_at = datetime.now(timezone.utc)
        _finish_task(task, "success", f"Revoked {app.code}")
        log_event(
            "ENTITLEMENT_REVOKED",
            "identity_entitlement",
            entitlement.id,
            {"application": app.code, "request_id": jml_request.id},
        )
    return ok


def revoke_all_active(jml_request, account) -> bool:
    active = IdentityEntitlement.query.filter_by(
        identity_account_id=account.id,
        status="active",
    ).all()
    return revoke_applications(jml_request, account, [e.application_id for e in active])


def disable_account(jml_request, account) -> bool:
    task = _start_task(jml_request.id, "disable_account")
    account.account_status = "disabled"
    account.disabled_at = datetime.now(timezone.utc)
    _finish_task(task, "success", f"Disabled account {account.username}")
    log_event(
        "ACCOUNT_DISABLED",
        "identity_account",
        account.id,
        {"request_id": jml_request.id, "username": account.username},
    )
    return True
