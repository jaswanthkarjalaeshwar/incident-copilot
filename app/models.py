"""
Pydantic schemas shared across the API layer.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class Severity(str, Enum):
    SEV1 = "SEV1"  # Critical business impact, customer-facing outage
    SEV2 = "SEV2"  # Major degradation, partial outage
    SEV3 = "SEV3"  # Minor issue, workaround exists
    SEV4 = "SEV4"  # Cosmetic / low impact


class TicketInput(BaseModel):
    ticket_id: str
    customer_name: Optional[str] = None
    subject: str
    description: str
    logs_text: Optional[str] = Field(
        default=None, description="Raw log excerpt pasted or extracted from an attachment"
    )
    screenshot_blob_url: Optional[str] = Field(
        default=None, description="Blob URL of an uploaded screenshot, if any"
    )


class KBArticle(BaseModel):
    id: str
    title: str
    content: str
    product_area: Optional[str] = None
    url: Optional[str] = None


class KBMatch(BaseModel):
    id: str
    title: str
    # Article text for the prompt. Left out of API responses to keep them small.
    content: str = Field(default="", exclude=True)
    score: float
    url: Optional[str] = None


class TriageResult(BaseModel):
    ticket_id: str
    severity: Severity
    business_impact_summary: str
    probable_root_causes: list[str]
    recommended_next_steps: list[str]
    related_kb_articles: list[KBMatch]
    confidence: float = Field(ge=0.0, le=1.0)
