from flask import Blueprint, render_template
from sqlalchemy import func

from app.auth.decorators import login_required_role
from app.models import JmlRequest

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required_role("admin", "hr", "operator")
def index():
    rows = (
        JmlRequest.query.with_entities(
            JmlRequest.request_type,
            JmlRequest.status,
            func.count(JmlRequest.id),
        )
        .group_by(JmlRequest.request_type, JmlRequest.status)
        .all()
    )
    totals = {
        "joiner": JmlRequest.query.filter_by(request_type="joiner", status="completed").count(),
        "mover": JmlRequest.query.filter_by(request_type="mover", status="completed").count(),
        "leaver": JmlRequest.query.filter_by(request_type="leaver", status="completed").count(),
        "pending": JmlRequest.query.filter_by(status="pending_approval").count(),
        "failed": JmlRequest.query.filter_by(status="failed").count(),
    }
    return render_template("reports/index.html", rows=rows, totals=totals)
