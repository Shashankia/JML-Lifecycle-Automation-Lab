"""Seed departments, roles, apps, packages, mappings, and demo users."""

from app.extensions import db
from app.models import (
    AccessPackage,
    AccessPackageItem,
    Application,
    Department,
    DepartmentRoleAccess,
    JobRole,
    User,
)


DEMO_USERS = (
    ("admin", "admin@jml.local", "Lab Admin", "admin", "Admin123!"),
    ("hr.user", "hr@jml.local", "Lab HR", "hr", "Hr123!"),
    ("approver", "approver@jml.local", "Lab Approver", "approver", "Approver123!"),
    ("operator", "operator@jml.local", "Lab Operator", "operator", "Operator123!"),
)


def seed_all():
    if User.query.first():
        return False

    departments = {
        "HR": Department(code="HR", name="Human Resources", description="People operations"),
        "ENG": Department(code="ENG", name="Engineering", description="Product engineering"),
        "FIN": Department(code="FIN", name="Finance", description="Finance and accounting"),
        "SAL": Department(code="SAL", name="Sales", description="Revenue organization"),
    }
    for dept in departments.values():
        db.session.add(dept)

    roles = {
        "ANALYST": JobRole(code="ANALYST", name="Analyst"),
        "ENGINEER": JobRole(code="ENGINEER", name="Engineer"),
        "MANAGER": JobRole(code="MANAGER", name="Manager"),
        "DIRECTOR": JobRole(code="DIRECTOR", name="Director"),
    }
    for role in roles.values():
        db.session.add(role)

    apps = {
        "EMAIL": Application(code="EMAIL", name="Corporate Email", sensitivity="standard"),
        "VPN": Application(code="VPN", name="VPN", sensitivity="standard"),
        "HRIS": Application(code="HRIS", name="HRIS Self-Service", sensitivity="standard"),
        "ERP": Application(
            code="ERP",
            name="Finance ERP",
            sensitivity="privileged",
            description="Finance only",
        ),
        "REPO": Application(
            code="REPO",
            name="Source Code Repo",
            sensitivity="privileged",
            description="Engineering",
        ),
    }
    for app in apps.values():
        db.session.add(app)

    db.session.flush()

    packages = {
        "ENG_DEFAULT": AccessPackage(code="ENG_DEFAULT", name="Engineering Default"),
        "FIN_DEFAULT": AccessPackage(code="FIN_DEFAULT", name="Finance Default"),
        "HR_DEFAULT": AccessPackage(code="HR_DEFAULT", name="HR Default"),
        "SAL_DEFAULT": AccessPackage(code="SAL_DEFAULT", name="Sales Default"),
    }
    for pkg in packages.values():
        db.session.add(pkg)
    db.session.flush()

    package_apps = {
        "ENG_DEFAULT": ["EMAIL", "VPN", "REPO"],
        "FIN_DEFAULT": ["EMAIL", "VPN", "ERP"],
        "HR_DEFAULT": ["EMAIL", "VPN", "HRIS"],
        "SAL_DEFAULT": ["EMAIL", "VPN"],
    }
    for pkg_code, app_codes in package_apps.items():
        for app_code in app_codes:
            db.session.add(
                AccessPackageItem(
                    access_package_id=packages[pkg_code].id,
                    application_id=apps[app_code].id,
                    access_level="user",
                )
            )

    dept_pkg = {
        "ENG": "ENG_DEFAULT",
        "FIN": "FIN_DEFAULT",
        "HR": "HR_DEFAULT",
        "SAL": "SAL_DEFAULT",
    }
    for dept_code, pkg_code in dept_pkg.items():
        for role in roles.values():
            db.session.add(
                DepartmentRoleAccess(
                    department_id=departments[dept_code].id,
                    job_role_id=role.id,
                    access_package_id=packages[pkg_code].id,
                    is_default=True,
                )
            )

    for username, email, full_name, role, password in DEMO_USERS:
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            role=role,
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)

    db.session.commit()
    return True
