from flask import Blueprint, render_template

from app.auth.decorators import login_required_role
from app.models import Employee, JmlRequest

hr_bp = Blueprint("hr", __name__, url_prefix="/hr")


@hr_bp.route("/")
@login_required_role("hr", "admin")
def dashboard():
    status_counts = {
        "pending": Employee.query.filter_by(employment_status="pending").count(),
        "active": Employee.query.filter_by(employment_status="active").count(),
        "terminated": Employee.query.filter_by(employment_status="terminated").count(),
    }
    open_requests = (
        JmlRequest.query.filter(
            JmlRequest.status.in_(("pending_approval", "in_progress", "failed"))
        )
        .order_by(JmlRequest.created_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "hr/dashboard.html",
        status_counts=status_counts,
        open_requests=open_requests,
    )
