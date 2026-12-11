from sqlalchemy import select, func
from sqlalchemy.orm import Session

from fastapi import Request

from app.models.audit_log import AuditLog


ALLOWED_STATUSES = {
    "success",
    "failure",
    "denied"
}


ALLOWED_DETAIL_FIELDS = {
    "reason",
    "target_user_id",
    "role_id",
    "role_name",
    "permission",
    "invitation_id",
    "attempted_email",
    "session_id",
    "removed_roles"
}


# FILTER ADDITIONAL INFORMATION

def sanitize_details(
    details: dict | None
) -> dict:

    if not details:

        return {}

    return {
        key: value
        for key, value in details.items()
        if key in ALLOWED_DETAIL_FIELDS
    }


# CREATE AUDIT LOG

def create_audit_log(
    db: Session,
    action: str,
    status: str,
    actor_user_id: int | None = None,
    organization_id: int | None = None,
    resource_type: str | None = None,
    resource_id: str | int | None = None,
    request: Request | None = None,
    details: dict | None = None
):

    if status not in ALLOWED_STATUSES:

        raise ValueError(
            "Invalid audit log status"
        )

    ip_address = None

    user_agent = None

    if request is not None:

        if request.client:

            ip_address = request.client.host[:45]

        user_agent = request.headers.get(
            "user-agent"
        )

        if user_agent:

            user_agent = user_agent[:500]

    audit_log = AuditLog(

        actor_user_id=actor_user_id,

        organization_id=organization_id,

        action=action,

        resource_type=resource_type,

        resource_id=(
            str(resource_id)
            if resource_id is not None
            else None
        ),

        status=status,

        ip_address=ip_address,

        user_agent=user_agent,

        details=sanitize_details(details)
    )

    db.add(audit_log)

    return audit_log


# GET ORGANIZATION AUDIT LOGS

def get_organization_audit_logs(
    organization_id: int,
    db: Session,
    action: str | None = None,
    status: str | None = None,
    actor_user_id: int | None = None,
    limit: int = 20,
    offset: int = 0
):

    filters = [
        AuditLog.organization_id == organization_id
    ]

    if action is not None:

        filters.append(
            AuditLog.action == action
        )

    if status is not None:

        filters.append(
            AuditLog.status == status
        )

    if actor_user_id is not None:

        filters.append(
            AuditLog.actor_user_id == actor_user_id
        )

    # COUNT MATCHING RECORDS

    total = db.scalar(

        select(func.count(AuditLog.id))

        .where(*filters)
    )

    # FETCH PAGINATED RECORDS

    logs = db.scalars(

        select(AuditLog)

        .where(*filters)

        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc()
        )

        .offset(offset)

        .limit(limit)

    ).all()

    return {

        "total": total,

        "limit": limit,

        "offset": offset,

        "logs": logs
    }