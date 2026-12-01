from app.models import Employee, IdentityEntitlement, User
from app.services.approval_service import decide
from app.services.joiner_service import create_joiner_request
from app.services.mover_service import create_mover_request


def _onboard(app, dept_role_ids, number, email):
    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        approver = User.query.filter_by(username="approver").first()
        req = create_joiner_request(
            actor=hr,
            employee_number=number,
            first_name="Casey",
            last_name="Mover",
            work_email=email,
            department_id=dept_role_ids["eng"],
            job_role_id=dept_role_ids["engineer"],
        )
        decide(req.id, approver, "approved")
        return req.employee_id


def test_mover_revokes_old_and_grants_new(app, dept_role_ids):
    employee_id = _onboard(app, dept_role_ids, "E2001", "casey.mover@example.com")

    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        approver = User.query.filter_by(username="approver").first()
        req = create_mover_request(
            actor=hr,
            employee_id=employee_id,
            to_department_id=dept_role_ids["fin"],
            to_job_role_id=dept_role_ids["analyst"],
            reason="Transfer to Finance",
        )
        decide(req.id, approver, "approved")

        employee = Employee.query.get(employee_id)
        assert employee.department.code == "FIN"
        active = IdentityEntitlement.query.filter_by(
            identity_account_id=employee.identity_account.id,
            status="active",
        ).all()
        codes = {e.application.code for e in active}
        assert codes == {"EMAIL", "VPN", "ERP"}
        assert "REPO" not in codes
