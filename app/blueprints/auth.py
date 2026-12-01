from datetime import datetime, timezone

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length

from app.auth.permissions import home_endpoint_for
from app.models import User
from app.services.audit_service import log_event

auth_bp = Blueprint("auth", __name__)


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=64)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Sign in")


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for(home_endpoint_for(current_user.role)))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(home_endpoint_for(current_user.role)))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user)
            user.last_login_at = datetime.now(timezone.utc)
            from app.extensions import db

            db.session.commit()
            log_event("USER_LOGIN", "user", user.id, {"username": user.username})
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for(home_endpoint_for(user.role)))

        log_event(
            "USER_LOGIN",
            "user",
            None,
            {"username": form.username.data.strip()},
            outcome="failure",
        )
        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    if current_user.is_authenticated:
        log_event("USER_LOGOUT", "user", current_user.id, {"username": current_user.username})
        logout_user()
    flash("Signed out.", "success")
    return redirect(url_for("auth.login"))
