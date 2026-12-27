"""Pydantic v2 request/response schemas (validation + normalisation)."""

import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LeadStatus(str, Enum):
    new = "new"
    contacted = "contacted"
    qualified = "qualified"
    disqualified = "disqualified"
    nurture = "nurture"
    won = "won"


class LeadCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., max_length=254)
    title: str = Field(default="", max_length=120)
    company: str = Field(default="", max_length=160)
    company_size: int = Field(default=0, ge=0, le=10_000_000)
    industry: str = Field(default="", max_length=80)
    hiring_signal: bool = False
    source: str = Field(default="unknown", max_length=60)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if not EMAIL_RE.match(email):
            raise ValueError("invalid email address")
        return email

    @field_validator("name", "title", "company", "industry")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("source")
    @classmethod
    def normalize_source(cls, value: str) -> str:
        return value.strip().lower() or "unknown"


class LeadOut(BaseModel):
    id: int
    name: str
    email: str
    title: str
    company: str
    company_size: int
    industry: str
    hiring_signal: bool
    source: str
    score: int
    route: str
    status: str
    breakdown: dict
    reasons: list
    duplicate: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StatusUpdate(BaseModel):
    status: LeadStatus


class StatsOut(BaseModel):
    total: int
    sales: int
    nurture: int
    average_score: float
    duplicates_blocked: int = 0


class HealthOut(BaseModel):
    status: str
    database: str
    version: str
    environment: str
