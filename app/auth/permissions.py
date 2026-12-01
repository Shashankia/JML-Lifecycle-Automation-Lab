ROLE_HOME = {
    "admin": "admin.dashboard",
    "hr": "hr.dashboard",
    "approver": "approvals.queue",
    "operator": "admin.dashboard",
}


def home_endpoint_for(role: str) -> str:
    return ROLE_HOME.get(role, "auth.login")
