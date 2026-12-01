from flask import Blueprint, abort, render_template

from app.auth.decorators import login_required_role
from app.models import Employee, IdentityEntitlement

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


@employees_bp.route("/")
@login_required_role("admin", "hr", "approver", "operator")
def list_employees():
    employees = Employee.query.order_by(Employee.employee_number).all()
    return render_template("employees/list.html", employees=employees)


@employees_bp.route("/<int:employee_id>")
@login_required_role("admin", "hr", "approver", "operator")
def detail(employee_id):
    employee = Employee.query.get_or_404(employee_id)
    entitlements = []
    if employee.identity_account:
        entitlements = (
            IdentityEntitlement.query.filter_by(
                identity_account_id=employee.identity_account.id
            )
            .order_by(IdentityEntitlement.id.desc())
            .all()
        )
    return render_template(
        "employees/detail.html",
        employee=employee,
        entitlements=entitlements,
    )
