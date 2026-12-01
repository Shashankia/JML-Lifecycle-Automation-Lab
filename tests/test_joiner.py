from app.models import Employee, IdentityEntitlement, JmlRequest, User
from app.services.approval_service import decide
from app.services.joiner_service import create_joiner_request


def test_joiner_happy_path(app, client, login, dept_role_ids):
    login(client, "hr.user", "Hr123!")
    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        approver = User.query.filter_by(username="approver").first()
        req = create_joiner_request(
            actor=hr,
            employee_number="E1001",
            first_name="Alex",
            last_name="Engineer",
            work_email="alex.engineer@example.com",
            department_id=dept_role_ids["eng"],
            job_role_id=dept_role_ids["engineer"],
            reason="New hire",
            assigned_approver_user_id=approver.id,
        )
        request_id = req.id
        employee_id = req.employee_id

    # Approver decides
    with app.app_context():
        approver = User.query.filter_by(username="approver").first()
        decide(request_id, approver, "approved", "Looks good")
        req = JmlRequest.query.get(request_id)
        employee = Employee.query.get(employee_id)
        assert req.status == "completed"
        assert employee.employment_status == "active"
        assert employee.identity_account is not None
        assert employee.identity_account.account_status == "active"
        active = IdentityEntitlement.query.filter_by(
            identity_account_id=employee.identity_account.id,
            status="active",
        ).all()
        codes = {e.application.code for e in active}
        assert codes == {"EMAIL", "VPN", "REPO"}


def test_joiner_rejection_does_not_provision(app, dept_role_ids):
    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        approver = User.query.filter_by(username="approver").first()
        req = create_joiner_request(
            actor=hr,
            employee_number="E1002",
            first_name="Sam",
            last_name="Rejected",
            work_email="sam.rejected@example.com",
            department_id=dept_role_ids["eng"],
            job_role_id=dept_role_ids["engineer"],
        )
        decide(req.id, approver, "rejected", "Incomplete")
        req = JmlRequest.query.get(req.id)
        employee = Employee.query.get(req.employee_id)
        assert req.status == "rejected"
        assert employee.employment_status == "pending"
        assert employee.identity_account is None


def test_self_approval_blocked(app, dept_role_ids):
    with app.app_context():
        hr = User.query.filter_by(username="hr.user").first()
        req = create_joiner_request(
            actor=hr,
            employee_number="E1003",
            first_name="Self",
            last_name="Approve",
            work_email="self.approve@example.com",
            department_id=dept_role_ids["eng"],
            job_role_id=dept_role_ids["engineer"],
        )
        from app.services.approval_service import ApprovalError
        import pytest

        with pytest.raises(ApprovalError):
            decide(req.id, hr, "approved", "self")
