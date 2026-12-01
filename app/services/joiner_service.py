import json

from app.extensions import db
from app.models import Employee, JmlRequest
from app.services.access_service import get_default_package
from app.services.audit_service import log_event
from app.services.provisioning_engine import run_joiner_provisioning


class JoinerError(Exception):
    pass


def create_joiner_request(
    *,
    actor,
    employee_number,
    first_name,
    last_name,
    work_email,
    department_id,
    job_role_id,
    hire_date=None,
    reason=None,
    assigned_approver_user_id=None,
):
    if Employee.query.filter_by(employee_number=employee_number).first():
        raise JoinerError("Employee number already exists")
    if Employee.query.filter_by(work_email=work_email.lower()).first():
        raise JoinerError("Work email already exists")

    mapping = get_default_package(department_id, job_role_id)
    if not mapping:
        raise JoinerError("No default access package mapped for this department and role")

    employee = Employee(
        employee_number=employee_number.strip(),
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        work_email=work_email.strip().lower(),
        department_id=department_id,
        job_role_id=job_role_id,
        manager_user_id=assigned_approver_user_id,
        employment_status="pending",
        hire_date=hire_date,
    )
    db.session.add(employee)
    db.session.flush()

    payload = {
        "employee_number": employee.employee_number,
        "first_name": employee.first_name,
        "last_name": employee.last_name,
        "work_email": employee.work_email,
        "department_id": department_id,
        "job_role_id": job_role_id,
        "access_package_id": mapping.access_package_id,
    }

    req = JmlRequest(
        request_type="joiner",
        status="pending_approval",
        employee_id=employee.id,
        requested_by_user_id=actor.id,
        assigned_approver_user_id=assigned_approver_user_id,
        effective_date=hire_date,
        reason=reason,
        joiner_payload_json=json.dumps(payload),
    )
    db.session.add(req)
    db.session.commit()

    log_event(
        "JOINER_REQUEST_CREATED",
        "jml_request",
        req.id,
        {"employee_id": employee.id, "employee_number": employee.employee_number},
    )
    return req


def execute_joiner(jml_request) -> bool:
    jml_request.status = "in_progress"
    db.session.commit()
    return run_joiner_provisioning(jml_request)
