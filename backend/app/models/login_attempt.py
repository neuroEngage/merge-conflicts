from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    UniqueConstraint,
    func
)

from app.database import Base


class LoginAttempt(Base):

    __tablename__ = "login_attempts"

    __table_args__ = (
        UniqueConstraint(
            "email",
            "ip_address",
            name="uq_login_attempt_email_ip"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    email = Column(
        String(254),
        nullable=False
    )

    ip_address = Column(
        String(45),
        nullable=False
    )

    failed_attempts = Column(
        Integer,
        nullable=False,
        server_default="0"
    )

    first_attempt_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    blocked_until = Column(
        DateTime(timezone=True),
        nullable=True
    )