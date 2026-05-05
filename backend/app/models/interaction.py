from __future__ import annotations

from datetime import date, datetime, time
from typing import Any, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Time, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class HCP(Base):
    __tablename__ = "hcps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True, unique=True)
    specialty: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    territory: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    interactions: Mapped[list["Interaction"]] = relationship(back_populates="hcp", cascade="all, delete-orphan")


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id", ondelete="CASCADE"), nullable=False, index=True)

    interaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    time: Mapped[time] = mapped_column(Time, nullable=False)

    attendees: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    topics_discussed: Mapped[str] = mapped_column(String, nullable=False, default="")
    materials_shared: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    samples_distributed: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    sentiment: Mapped[str] = mapped_column(String(20), nullable=False, default="Neutral")
    outcomes: Mapped[str] = mapped_column(String, nullable=False, default="")
    followup_actions: Mapped[str] = mapped_column(String, nullable=False, default="")
    ai_suggestions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    raw_chat_log: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)

    created_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    hcp: Mapped[HCP] = relationship(back_populates="interactions")

