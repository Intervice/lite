# app.models.user
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    hashed_passoword: Mapped[str] = mapped_column(String(255), unique=False, nullable=False)
    is_support: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    
    created_tickets: Mapped[list["Ticket"]] = relationship("Ticket", foreign_keys="Ticket.author_id", back_populates="author")  # type: ignore
    assigned_tickets: Mapped[list["Ticket"]] = relationship("Ticket", foreign_keys="Ticket.support_id", back_populates="support")  # type: ignore
    