from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import SelectField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from app.auth.decorators import login_required_role
from app.models import Application, JmlRequest
from app.services.access_service import get_default_package, package_application_map
from app.services.approval_service import ApprovalError, decide
from app.services.mover_service import preview_mover_diff

approvals_bp = Blueprint("approvals", __name__, url_prefix="/approvals")


class DecisionForm(FlaskForm):
    decision = SelectField(
        "Decision",
        choices=[("approved", "Approve"), ("rejected", "Reject")],
        validators=[DataRequired()],
    )
    comments = TextAreaField("Comments", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Submit decision")


@approvals_bp.route("/")
@login_required_role("approver", "admin")
def queue():
    pending = (
        JmlRequest.query.filter_by(status="pending_approval")
        .order_by(JmlRequest.created_at.asc())
        .all()
    )
    return render_template("approvals/queue.html", pending=pending)


@approvals_bp.route("/<int:request_id>", methods=["GET", "POST"])
@login_required_role("approver", "admin")
def detail(request_id):
    req = JmlRequest.query.get_or_404(request_id)
    form = DecisionForm()
    access_preview = []
    mover_diff = None

    if req.request_type == "joiner" and req.employee:
        mapping = get_default_package(
            req.employee.department_id, req.employee.job_role_id
        )
        if mapping:
            app_map = package_application_map(mapping.access_package_id)
            for app_id, level in app_map.items():
                app = Application.query.get(app_id)
                access_preview.append({"code": app.code, "name": app.name, "level": level, "sensitivity": app.sensitivity})

    if req.request_type == "mover":
        mover_diff = preview_mover_diff(req)

    if form.validate_on_submit() and req.status == "pending_approval":
        try:
            decide(
                req.id,
                current_user,
                form.decision.data,
                form.comments.data.strip() if form.comments.data else None,
            )
            flash("Decision recorded.", "success")
            return redirect(url_for("approvals.detail", request_id=req.id))
        except ApprovalError as exc:
            flash(str(exc), "danger")

    return render_template(
        "approvals/detail.html",
        req=req,
        form=form,
        access_preview=access_preview,
        mover_diff=mover_diff,
        applications={a.id: a for a in Application.query.all()},
    )
