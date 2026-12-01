from datetime import datetime, timezone

from app.extensions import db


class IdentityAccount(db.Model):
    __tablename__ = "identity_accounts"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(
        db.Integer, db.ForeignKey("employees.id"), unique=True, nullable=False
    )
    username = db.Column(db.String(80), unique=True, nullable=False)
    display_name = db.Column(db.String(160), nullable=False)
    account_status = db.Column(db.String(32), nullable=False, default="pending")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    disabled_at = db.Column(db.DateTime, nullable=True)
    last_provisioned_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", back_populates="identity_account")
    entitlements = db.relationship(
        "IdentityEntitlement", back_populates="identity_account", lazy=True
    )


class IdentityEntitlement(db.Model):
    __tablename__ = "identity_entitlements"

    id = db.Column(db.Integer, primary_key=True)
    identity_account_id = db.Column(
        db.Integer, db.ForeignKey("identity_accounts.id"), nullable=False
    )
    application_id = db.Column(
        db.Integer, db.ForeignKey("applications.id"), nullable=False
    )
    access_level = db.Column(db.String(32), nullable=False, default="user")
    status = db.Column(db.String(32), nullable=False, default="active")
    granted_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    revoked_at = db.Column(db.DateTime, nullable=True)
    source_request_id = db.Column(
        db.Integer, db.ForeignKey("jml_requests.id"), nullable=True
    )

    identity_account = db.relationship("IdentityAccount", back_populates="entitlements")
    application = db.relationship("Application")
