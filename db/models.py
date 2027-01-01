from db.base import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, 
                                          index = True)
    balance: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone = True), server_default = func.now())

class HandHistory(Base):
    __tablename__ = "hand_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    table_id: Mapped[str] = mapped_column(index = True)
    player0_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    player1_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    winner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), 
                                           nullable = True)
    pot: Mapped[int] = mapped_column()
    board: Mapped[list[str]] = mapped_column(JSONB)
    finished_at: Mapped[datetime] = mapped_column(
        DateTime(timezone = True), server_default = func.now())

