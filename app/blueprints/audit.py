from flask import Blueprint, abort, render_template, request

from app.auth.decorators import login_required_role
from app.models import AuditEvent

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")


@audit_bp.route("/")
@login_required_role("admin", "hr", "operator")
def list_events():
    action = (request.args.get("action") or "").strip()
    query = AuditEvent.query.order_by(AuditEvent.id.desc())
    if action:
        query = query.filter(AuditEvent.action == action)
    events = query.limit(100).all()
    return render_template("audit/list.html", events=events, action=action)


@audit_bp.route("/", methods=["POST", "PUT", "PATCH", "DELETE"])
@audit_bp.route("/<int:event_id>", methods=["POST", "PUT", "PATCH", "DELETE"])
@login_required_role("admin", "hr", "operator")
def immutable(event_id=None):
    abort(405)
