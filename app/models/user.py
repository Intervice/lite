# app.models.user
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String, Boolean, Enum, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum

class UserRole(str, enum.Enum):
    CLIENT = "client"
    MASTER = "master"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), unique=False, nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.CLIENT)
    telegram_id: Mapped[BigInteger | None] = mapped_column(BigInteger, unique=True, nullable=True)
    telegram_username: Mapped[str | None] = mapped_column(String(100), nullable=True) 
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    created_tickets: Mapped[list["Ticket"]] = relationship("Ticket", foreign_keys="Ticket.author_id", back_populates="author")  # type: ignore
    assigned_tickets: Mapped[list["Ticket"]] = relationship("Ticket", foreign_keys="Ticket.support_id", back_populates="support")  # type: ignore
    telegram_tokens: Mapped[list["TelegramLinkToken"]] = relationship(back_populates="user", cascade="all, delete-orphan") # type: ignore   