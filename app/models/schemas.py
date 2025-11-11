"""Pydantic models for request and response schemas."""
from typing import List, Optional
from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Response model for PDF upload endpoint."""
    message: str
    document_id: str
    filename: str
    chunks_count: int


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    question: str = Field(..., min_length=1, description="Question to ask about the document")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of relevant chunks to retrieve")


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    answer: str
    context: List[str]
    document_ids: Optional[List[str]] = None


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    status: str
    version: str
    ollama_available: bool
    vector_db_available: bool


class ErrorResponse(BaseModel):
    """Standard error response model."""
    error: str
    detail: Optional[str] = None
