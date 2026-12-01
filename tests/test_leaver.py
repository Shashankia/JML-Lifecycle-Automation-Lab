from app.models import Employee, IdentityEntitlement, User
from app.services.approval_service import decide
from app.services.joiner_service import create_joiner_request
from app.services.leaver_service import create_leaver_request


def test_leaver_disables_account_and_revokes_all(app, dept_role_ids):
    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        approver = User.query.filter_by(username="approver").first()
        join = create_joiner_request(
            actor=hr,
            employee_number="E3001",
            first_name="Lee",
            last_name="Leaver",
            work_email="lee.leaver@example.com",
            department_id=dept_role_ids["eng"],
            job_role_id=dept_role_ids["engineer"],
        )
        decide(join.id, approver, "approved")
        employee_id = join.employee_id

        leave = create_leaver_request(
            actor=hr,
            employee_id=employee_id,
            last_working_day="2026-12-01",
            reason="Resignation",
        )
        decide(leave.id, approver, "approved")

        employee = Employee.query.get(employee_id)
        assert employee.employment_status == "terminated"
        assert employee.identity_account.account_status == "disabled"
        active = IdentityEntitlement.query.filter_by(
            identity_account_id=employee.identity_account.id,
            status="active",
        ).count()
        assert active == 0
