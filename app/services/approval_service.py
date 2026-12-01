from app.extensions import db
from app.models import Approval, JmlRequest
from app.services.audit_service import log_event
from app.services.joiner_service import execute_joiner
from app.services.leaver_service import execute_leaver
from app.services.mover_service import execute_mover


class ApprovalError(Exception):
    pass


def decide(request_id: int, actor, decision: str, comments=None):
    if decision not in {"approved", "rejected"}:
        raise ApprovalError("Decision must be approved or rejected")

    req = JmlRequest.query.get(request_id)
    if not req:
        raise ApprovalError("Request not found")
    if req.status != "pending_approval":
        raise ApprovalError("Request is not pending approval")
    if req.requested_by_user_id == actor.id and actor.role != "admin":
        raise ApprovalError("Self-approval is not allowed")

    approval = Approval(
        jml_request_id=req.id,
        approver_user_id=actor.id,
        decision=decision,
        comments=comments,
    )
    db.session.add(approval)

    if decision == "rejected":
        req.status = "rejected"
        db.session.commit()
        action = {
            "joiner": "JOINER_REJECTED",
            "mover": "MOVER_REJECTED",
            "leaver": "LEAVER_REJECTED",
        }[req.request_type]
        log_event(action, "jml_request", req.id, {"comments": comments})
        return req

    req.status = "approved"
    db.session.commit()
    action = {
        "joiner": "JOINER_APPROVED",
        "mover": "MOVER_APPROVED",
        "leaver": "LEAVER_APPROVED",
    }[req.request_type]
    log_event(action, "jml_request", req.id, {"comments": comments})

    if req.request_type == "joiner":
        execute_joiner(req)
    elif req.request_type == "mover":
        execute_mover(req)
    elif req.request_type == "leaver":
        execute_leaver(req)
    else:
        raise ApprovalError(f"Unknown request type {req.request_type}")

    return JmlRequest.query.get(req.id)
