from app.models import AccessPackageItem, DepartmentRoleAccess, IdentityEntitlement


def get_default_package(department_id: int, job_role_id: int):
    return DepartmentRoleAccess.query.filter_by(
        department_id=department_id,
        job_role_id=job_role_id,
        is_default=True,
    ).first()


def package_application_map(access_package_id: int) -> dict:
    """Return {application_id: access_level} for a package."""
    items = AccessPackageItem.query.filter_by(access_package_id=access_package_id).all()
    return {item.application_id: item.access_level for item in items}


def active_entitlement_map(identity_account_id: int) -> dict:
    rows = IdentityEntitlement.query.filter_by(
        identity_account_id=identity_account_id,
        status="active",
    ).all()
    return {row.application_id: row.access_level for row in rows}


def compute_access_diff(old_package_id, new_package_id):
    old_map = package_application_map(old_package_id) if old_package_id else {}
    new_map = package_application_map(new_package_id) if new_package_id else {}

    old_ids = set(old_map)
    new_ids = set(new_map)

    return {
        "revoke": sorted(old_ids - new_ids),
        "grant": sorted(new_ids - old_ids),
        "keep": sorted(old_ids & new_ids),
        "old_map": old_map,
        "new_map": new_map,
    }
