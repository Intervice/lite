# app.models.ticket
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum

class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "CLOSED"

class Ticket(Base):
    __tablename__ = "tickets"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[TicketStatus] = mapped_column(Enum(TicketStatus), default=TicketStatus.OPEN)
    
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    support_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    
    author: Mapped["User"] = relationship("User", foreign_keys=[author_id], back_populates="created_tickets") # type: ignore
    support: Mapped["User | None"] = relationship("User", foreign_keys=[support_id], back_populates="assigned_tickets") # type: ignore
    resolution: Mapped["Resolution | None"] = relationship("Resolution", back_populates="ticket", uselist=False, cascade="all, delete-orphan")  # type: ignore
    