"""SQLAlchemy models for DATA 260 HW4 and HW5."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hw4_backend.database import Base


class User(Base):
    """Application user with a securely hashed password."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    username: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="reader",
        server_default="reader",
    )

    sessions: Mapped[list[UserSession]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserSession(Base):
    """Server-side authentication session."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    session_token: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    user: Mapped[User] = relationship(
        back_populates="sessions",
    )


class TransitAgency(Base):
    """Transit agency responsible for municipal incidents."""

    __tablename__ = "transit_agencies"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    agency_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    service_area: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    contact_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    incidents: Mapped[list[Incident]] = relationship(
        back_populates="agency",
        passive_deletes=True,
    )


class Incident(Base):
    """Primary municipal-transit incident entity."""

    __tablename__ = "incidents"
    __table_args__ = (Index("idx_incidents_category", "category"),)

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    incident_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
    )
    incident_title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    route_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    submitter_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    affected_vehicle_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    agency_id: Mapped[int] = mapped_column(
        ForeignKey(
            "transit_agencies.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    agency: Mapped[TransitAgency] = relationship(
        back_populates="incidents",
    )
    notes: Mapped[list[IncidentNote]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
    )


class IncidentNote(Base):
    """Related record used in the N+1 query comparison."""

    __tablename__ = "incident_notes"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
    )
    note_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    incident: Mapped[Incident | None] = relationship(
        back_populates="notes",
    )
