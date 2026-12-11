from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Text,
    DateTime,
    CheckConstraint,
    Index,
    func,
    text
)

from sqlalchemy.dialects.postgresql import JSONB

from app.database import Base


class AuditLog(Base):

    __tablename__ = "audit_logs"

    __table_args__ = (

        CheckConstraint(
            "status IN ('success', 'failure', 'denied')",
            name="check_audit_log_status"
        ),

        Index(
            "ix_audit_logs_organization_created",
            "organization_id",
            "created_at"
        ),

        Index(
            "ix_audit_logs_actor_created",
            "actor_user_id",
            "created_at"
        ),
    )

    id = Column(
        BigInteger,
        primary_key=True
    )

    actor_user_id = Column(
        Integer,
        nullable=True
    )

    organization_id = Column(
        Integer,
        nullable=True
    )

    action = Column(
        String(100),
        nullable=False,
        index=True
    )

    resource_type = Column(
        String(50),
        nullable=True
    )

    resource_id = Column(
        String(100),
        nullable=True
    )

    status = Column(
        String(20),
        nullable=False
    )

    ip_address = Column(
        String(45),
        nullable=True
    )

    user_agent = Column(
        Text,
        nullable=True
    )

    details = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb")
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )