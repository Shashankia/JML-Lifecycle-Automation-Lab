from functools import wraps

from flask import abort, flash, redirect, request, url_for
from flask_login import current_user


def login_required_role(*roles):
    """Require an authenticated user whose role is one of the allowed roles."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login", next=request.path))
            if not current_user.is_active:
                abort(403)
            if roles and current_user.role not in roles:
                flash("You do not have permission to access that page.", "danger")
                abort(403)
            return view_func(*args, **kwargs)

        return wrapper

    return decorator
