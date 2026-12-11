from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):

    id: int

    actor_user_id: int | None

    organization_id: int | None

    action: str

    resource_type: str | None

    resource_id: str | None

    status: str

    ip_address: str | None

    user_agent: str | None

    details: dict

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AuditLogListResponse(BaseModel):

    total: int

    limit: int

    offset: int

    logs: list[AuditLogResponse]