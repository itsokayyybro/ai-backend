from pydantic import BaseModel
from typing import Optional
from enum import Enum


class ReportDepth(str, Enum):
    brief = "brief"
    detailed = "detailed"


class ReportFormat(str, Enum):
    markdown = "markdown"
    html = "html"


class ReportRequest(BaseModel):
    topic: str
    depth: ReportDepth = ReportDepth.detailed
    format: ReportFormat = ReportFormat.markdown
    stream: bool = False


class SourceReference(BaseModel):
    title: str
    url: str
    relevance: str


class ReportSection(BaseModel):
    heading: str
    content: str


class ReportResponse(BaseModel):
    title: str
    topic: str
    summary: str
    sections: list[ReportSection]
    sources: list[SourceReference]
    word_count: int
    depth: str
    format: str
    total_duration_seconds: float