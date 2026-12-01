import json

from flask import request
from flask_login import current_user

from app.extensions import db
from app.models import AuditEvent


def log_event(
    action: str,
    entity_type: str,
    entity_id=None,
    details=None,
    outcome: str = "success",
    actor_user_id=None,
):
    actor_id = actor_user_id
    if actor_id is None and current_user and current_user.is_authenticated:
        actor_id = current_user.id

    ip_address = None
    try:
        ip_address = request.remote_addr
    except RuntimeError:
        ip_address = None

    event = AuditEvent(
        actor_user_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details_json=json.dumps(details) if details is not None else None,
        ip_address=ip_address,
        outcome=outcome,
    )
    db.session.add(event)
    db.session.commit()
    return event
