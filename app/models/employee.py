from datetime import datetime, timezone

from app.extensions import db


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    employee_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    work_email = db.Column(db.String(120), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id"), nullable=False)
    manager_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    employment_status = db.Column(
        db.String(32), nullable=False, default="pending", index=True
    )
    hire_date = db.Column(db.String(32), nullable=True)
    termination_date = db.Column(db.String(32), nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    department = db.relationship("Department", back_populates="employees")
    job_role = db.relationship("JobRole", back_populates="employees")
    manager = db.relationship("User", foreign_keys=[manager_user_id])
    identity_account = db.relationship(
        "IdentityAccount", back_populates="employee", uselist=False
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
