
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from app.database import Base


class Organization(Base):

    __tablename__ = "organizations"

    id = Column(
        Integer,
        primary_key=True
    )

    name = Column(
        String(150),
        nullable=False
    )

    is_active = Column(
        Boolean,
        nullable=False,
        server_default="true"
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
