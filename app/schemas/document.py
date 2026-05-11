from pydantic import BaseModel
from typing import Optional


class DocumentResponse(BaseModel):
    doc_id: str
    filename: str
    chunks_created: int
    total_pages: int


class QueryRequest(BaseModel):
    query: str
    k: int = 3
    stream: bool = False


class QueryResult(BaseModel):
    content: str
    filename: str
    doc_id: str
    similarity_score: float


class QueryResponse(BaseModel):
    query: str
    results: list[QueryResult]
    
class SourceReference(BaseModel):
    filename: str
    doc_id: str
    similarity_score: float
    excerpt: str


class RAGResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceReference]
    tokens_used: int