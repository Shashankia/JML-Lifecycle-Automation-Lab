from app.extensions import db


class Application(db.Model):
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    sensitivity = db.Column(db.String(32), nullable=False, default="standard")
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class AccessPackage(db.Model):
    __tablename__ = "access_packages"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    items = db.relationship("AccessPackageItem", back_populates="access_package", lazy=True)


class AccessPackageItem(db.Model):
    __tablename__ = "access_package_items"
    __table_args__ = (
        db.UniqueConstraint("access_package_id", "application_id", name="uq_package_app"),
    )

    id = db.Column(db.Integer, primary_key=True)
    access_package_id = db.Column(
        db.Integer, db.ForeignKey("access_packages.id"), nullable=False
    )
    application_id = db.Column(
        db.Integer, db.ForeignKey("applications.id"), nullable=False
    )
    access_level = db.Column(db.String(32), nullable=False, default="user")

    access_package = db.relationship("AccessPackage", back_populates="items")
    application = db.relationship("Application")


class DepartmentRoleAccess(db.Model):
    __tablename__ = "department_role_access"
    __table_args__ = (
        db.UniqueConstraint("department_id", "job_role_id", name="uq_dept_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id"), nullable=False)
    access_package_id = db.Column(
        db.Integer, db.ForeignKey("access_packages.id"), nullable=False
    )
    is_default = db.Column(db.Boolean, nullable=False, default=True)

    department = db.relationship("Department")
    job_role = db.relationship("JobRole")
    access_package = db.relationship("AccessPackage")
