from flask import Blueprint, render_template
from sqlalchemy import func

from app.auth.decorators import login_required_role
from app.models import (
    AccessPackage,
    Application,
    Department,
    Employee,
    IdentityAccount,
    JmlRequest,
    ProvisioningTask,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required_role("admin", "operator")
def dashboard():
    pending = JmlRequest.query.filter_by(status="pending_approval").count()
    failed_tasks = ProvisioningTask.query.filter_by(status="failed").count()
    active_employees = Employee.query.filter_by(employment_status="active").count()
    disabled_accounts = IdentityAccount.query.filter_by(account_status="disabled").count()
    recent_requests = (
        JmlRequest.query.order_by(JmlRequest.created_at.desc()).limit(8).all()
    )
    failed = (
        ProvisioningTask.query.filter_by(status="failed")
        .order_by(ProvisioningTask.id.desc())
        .limit(8)
        .all()
    )
    return render_template(
        "admin/dashboard.html",
        pending=pending,
        failed_tasks=failed_tasks,
        active_employees=active_employees,
        disabled_accounts=disabled_accounts,
        recent_requests=recent_requests,
        failed=failed,
        departments=Department.query.count(),
        applications=Application.query.count(),
        packages=AccessPackage.query.count(),
    )


@admin_bp.route("/catalog")
@login_required_role("admin")
def catalog():
    return render_template(
        "admin/catalog.html",
        departments=Department.query.order_by(Department.code).all(),
        applications=Application.query.order_by(Application.code).all(),
        packages=AccessPackage.query.order_by(AccessPackage.code).all(),
    )
