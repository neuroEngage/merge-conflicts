
from sqlalchemy import String, DateTime, ForeignKey, BigInteger, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    connection_id: Mapped[int | None] = mapped_column(
        ForeignKey("connections.id", ondelete="CASCADE"),
        nullable=True
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    resource_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    source_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    location: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )

    file_size: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
