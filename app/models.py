"""Database model for a lead."""

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), default="")
    company: Mapped[str] = mapped_column(String(160), default="")
    company_size: Mapped[int] = mapped_column(Integer, default=0)
    industry: Mapped[str] = mapped_column(String(80), default="")
    hiring_signal: Mapped[bool] = mapped_column(Boolean, default=False)
    # Kahan se aaya: clay / website / apollo / manual ... (dashboard source column)
    source: Mapped[str] = mapped_column(String(60), default="unknown", index=True)

    score: Mapped[int] = mapped_column(Integer, default=0, index=True)
    route: Mapped[str] = mapped_column(String(20), default="nurture", index=True)
    status: Mapped[str] = mapped_column(String(20), default="new", index=True)
    breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    reasons: Mapped[list] = mapped_column(JSON, default=list)

    # Idempotency: same key replayed -> return the original lead, no dup row.
    idempotency_key: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class DuplicateEvent(Base):
    """Har roka gaya duplicate yahan likha jata hai.

    Isi table ki count /stats me duplicates_blocked hai - real number,
    andaza nahi. Reason: idempotency (wahi request dobara),
    email (wahi banda dobara), race (ek hi pal me do request).
    """

    __tablename__ = "duplicate_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reason: Mapped[str] = mapped_column(String(20), index=True)
    email: Mapped[str] = mapped_column(String(254), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
