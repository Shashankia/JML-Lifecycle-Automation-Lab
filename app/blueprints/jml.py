from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional

from app.auth.decorators import login_required_role
from app.models import Department, Employee, JobRole, JmlRequest, User
from app.services.joiner_service import JoinerError, create_joiner_request
from app.services.leaver_service import LeaverError, create_leaver_request
from app.services.mover_service import MoverError, create_mover_request, preview_mover_diff

jml_bp = Blueprint("jml", __name__, url_prefix="/jml")


def _dept_choices():
    return [(d.id, f"{d.code} — {d.name}") for d in Department.query.filter_by(is_active=True).all()]


def _role_choices():
    return [(r.id, f"{r.code} — {r.name}") for r in JobRole.query.filter_by(is_active=True).all()]


def _approver_choices():
    users = User.query.filter(User.role.in_(("approver", "admin")), User.is_active.is_(True)).all()
    return [(0, "— Unassigned —")] + [(u.id, f"{u.full_name} ({u.role})") for u in users]


def _active_employee_choices():
    employees = Employee.query.filter_by(employment_status="active").order_by(Employee.employee_number).all()
    return [(e.id, f"{e.employee_number} — {e.full_name}") for e in employees]


class JoinerForm(FlaskForm):
    employee_number = StringField("Employee number", validators=[DataRequired(), Length(max=32)])
    first_name = StringField("First name", validators=[DataRequired(), Length(max=80)])
    last_name = StringField("Last name", validators=[DataRequired(), Length(max=80)])
    work_email = StringField("Work email", validators=[DataRequired(), Email(), Length(max=120)])
    department_id = SelectField("Department", coerce=int, validators=[DataRequired()])
    job_role_id = SelectField("Job role", coerce=int, validators=[DataRequired()])
    hire_date = StringField("Hire date (YYYY-MM-DD)", validators=[Optional(), Length(max=32)])
    assigned_approver_user_id = SelectField("Approver", coerce=int, validators=[Optional()])
    reason = TextAreaField("Reason", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Submit joiner request")


class MoverForm(FlaskForm):
    employee_id = SelectField("Employee", coerce=int, validators=[DataRequired()])
    to_department_id = SelectField("New department", coerce=int, validators=[DataRequired()])
    to_job_role_id = SelectField("New job role", coerce=int, validators=[DataRequired()])
    effective_date = StringField("Effective date", validators=[Optional(), Length(max=32)])
    assigned_approver_user_id = SelectField("Approver", coerce=int, validators=[Optional()])
    reason = TextAreaField("Reason", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Submit mover request")


class LeaverForm(FlaskForm):
    employee_id = SelectField("Employee", coerce=int, validators=[DataRequired()])
    last_working_day = StringField("Last working day", validators=[Optional(), Length(max=32)])
    assigned_approver_user_id = SelectField("Approver", coerce=int, validators=[Optional()])
    reason = TextAreaField("Reason", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Submit leaver request")


@jml_bp.route("/requests")
@login_required_role("admin", "hr", "approver", "operator")
def request_list():
    requests = JmlRequest.query.order_by(JmlRequest.created_at.desc()).limit(50).all()
    return render_template("jml/request_list.html", requests=requests)


@jml_bp.route("/requests/<int:request_id>")
@login_required_role("admin", "hr", "approver", "operator")
def request_detail(request_id):
    req = JmlRequest.query.get_or_404(request_id)
    mover_diff = preview_mover_diff(req) if req.request_type == "mover" else None
    return render_template("jml/request_detail.html", req=req, mover_diff=mover_diff)


@jml_bp.route("/joiner", methods=["GET", "POST"])
@login_required_role("hr", "admin")
def joiner():
    form = JoinerForm()
    form.department_id.choices = _dept_choices()
    form.job_role_id.choices = _role_choices()
    form.assigned_approver_user_id.choices = _approver_choices()

    if form.validate_on_submit():
        approver_id = form.assigned_approver_user_id.data or None
        if approver_id == 0:
            approver_id = None
        try:
            req = create_joiner_request(
                actor=current_user,
                employee_number=form.employee_number.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                work_email=form.work_email.data,
                department_id=form.department_id.data,
                job_role_id=form.job_role_id.data,
                hire_date=form.hire_date.data or None,
                reason=form.reason.data or None,
                assigned_approver_user_id=approver_id,
            )
            flash(f"Joiner request #{req.id} submitted for approval.", "success")
            return redirect(url_for("jml.request_detail", request_id=req.id))
        except JoinerError as exc:
            flash(str(exc), "danger")

    return render_template("jml/joiner.html", form=form)


@jml_bp.route("/mover", methods=["GET", "POST"])
@login_required_role("hr", "admin")
def mover():
    form = MoverForm()
    form.employee_id.choices = _active_employee_choices() or [(0, "— No active employees —")]
    form.to_department_id.choices = _dept_choices()
    form.to_job_role_id.choices = _role_choices()
    form.assigned_approver_user_id.choices = _approver_choices()

    if form.validate_on_submit():
        approver_id = form.assigned_approver_user_id.data or None
        if approver_id == 0:
            approver_id = None
        try:
            req = create_mover_request(
                actor=current_user,
                employee_id=form.employee_id.data,
                to_department_id=form.to_department_id.data,
                to_job_role_id=form.to_job_role_id.data,
                reason=form.reason.data or None,
                effective_date=form.effective_date.data or None,
                assigned_approver_user_id=approver_id,
            )
            flash(f"Mover request #{req.id} submitted for approval.", "success")
            return redirect(url_for("jml.request_detail", request_id=req.id))
        except MoverError as exc:
            flash(str(exc), "danger")

    return render_template("jml/mover.html", form=form)


@jml_bp.route("/leaver", methods=["GET", "POST"])
@login_required_role("hr", "admin")
def leaver():
    form = LeaverForm()
    # Active and on_leave can leave; design used active primarily.
    employees = Employee.query.filter(
        Employee.employment_status.in_(("active", "on_leave"))
    ).order_by(Employee.employee_number).all()
    form.employee_id.choices = [(e.id, f"{e.employee_number} — {e.full_name}") for e in employees] or [
        (0, "— No eligible employees —")
    ]
    form.assigned_approver_user_id.choices = _approver_choices()

    if form.validate_on_submit():
        approver_id = form.assigned_approver_user_id.data or None
        if approver_id == 0:
            approver_id = None
        try:
            req = create_leaver_request(
                actor=current_user,
                employee_id=form.employee_id.data,
                last_working_day=form.last_working_day.data or None,
                reason=form.reason.data or None,
                assigned_approver_user_id=approver_id,
            )
            flash(f"Leaver request #{req.id} submitted for approval.", "success")
            return redirect(url_for("jml.request_detail", request_id=req.id))
        except LeaverError as exc:
            flash(str(exc), "danger")

    return render_template("jml/leaver.html", form=form)
