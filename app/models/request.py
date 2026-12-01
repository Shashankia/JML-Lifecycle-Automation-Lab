from datetime import datetime, timezone

from app.extensions import db

REQUEST_TYPES = frozenset({"joiner", "mover", "leaver"})
REQUEST_STATUSES = frozenset({
    "draft",
    "pending_approval",
    "approved",
    "rejected",
    "in_progress",
    "completed",
    "failed",
    "cancelled",
})


class JmlRequest(db.Model):
    __tablename__ = "jml_requests"

    id = db.Column(db.Integer, primary_key=True)
    request_type = db.Column(db.String(32), nullable=False, index=True)
    status = db.Column(db.String(32), nullable=False, default="pending_approval", index=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    requested_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_approver_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=True
    )
    effective_date = db.Column(db.String(32), nullable=True)
    reason = db.Column(db.Text, nullable=True)
    joiner_payload_json = db.Column(db.Text, nullable=True)
    mover_from_department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id"), nullable=True
    )
    mover_to_department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id"), nullable=True
    )
    mover_from_job_role_id = db.Column(
        db.Integer, db.ForeignKey("job_roles.id"), nullable=True
    )
    mover_to_job_role_id = db.Column(
        db.Integer, db.ForeignKey("job_roles.id"), nullable=True
    )
    leaver_last_working_day = db.Column(db.String(32), nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    completed_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee")
    requested_by = db.relationship("User", foreign_keys=[requested_by_user_id])
    assigned_approver = db.relationship("User", foreign_keys=[assigned_approver_user_id])
    approvals = db.relationship("Approval", back_populates="jml_request", lazy=True)
    tasks = db.relationship("ProvisioningTask", back_populates="jml_request", lazy=True)
    from_department = db.relationship("Department", foreign_keys=[mover_from_department_id])
    to_department = db.relationship("Department", foreign_keys=[mover_to_department_id])
    from_job_role = db.relationship("JobRole", foreign_keys=[mover_from_job_role_id])
    to_job_role = db.relationship("JobRole", foreign_keys=[mover_to_job_role_id])


class Approval(db.Model):
    __tablename__ = "approvals"

    id = db.Column(db.Integer, primary_key=True)
    jml_request_id = db.Column(
        db.Integer, db.ForeignKey("jml_requests.id"), nullable=False
    )
    approver_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    decision = db.Column(db.String(32), nullable=False)
    comments = db.Column(db.Text, nullable=True)
    decided_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    jml_request = db.relationship("JmlRequest", back_populates="approvals")
    approver = db.relationship("User")


class ProvisioningTask(db.Model):
    __tablename__ = "provisioning_tasks"

    id = db.Column(db.Integer, primary_key=True)
    jml_request_id = db.Column(
        db.Integer, db.ForeignKey("jml_requests.id"), nullable=False
    )
    task_type = db.Column(db.String(64), nullable=False)
    target_application_id = db.Column(
        db.Integer, db.ForeignKey("applications.id"), nullable=True
    )
    status = db.Column(db.String(32), nullable=False, default="pending")
    message = db.Column(db.Text, nullable=True)
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)
    attempt_count = db.Column(db.Integer, nullable=False, default=0)

    jml_request = db.relationship("JmlRequest", back_populates="tasks")
    target_application = db.relationship("Application")
