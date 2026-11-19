# app.models.resolution
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class Resolution(Base): 
    __tablename__ = "resolutions"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    solution_text: Mapped[str] = mapped_column(String(1000), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), nullable=False, unique=True)
    
    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="resolution") # type: ignore
