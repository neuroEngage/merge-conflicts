from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    CheckConstraint,
    func
)

from app.database import Base


class Invitation(Base):

    __tablename__ = "invitations"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'cancelled')",
            name="check_invitation_status"
        ),
    )

    id = Column(
        Integer,
        primary_key=True
    )

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    email = Column(
        String(254),
        nullable=False
    )

    role_id = Column(
        Integer,
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False
    )

    invited_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    token_hash = Column(
        String(64),
        unique=True,
        nullable=False
    )

    status = Column(
        String(20),
        nullable=False,
        server_default="pending"
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    accepted_at = Column(
        DateTime(timezone=True),
        nullable=True
    )