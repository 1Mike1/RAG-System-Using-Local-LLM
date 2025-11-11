"""Data models for internal document handling."""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    """Model representing a chunk of text from a document."""
    chunk_id: str
    document_id: str
    text: str
    page_number: int
    chunk_index: int
    metadata: dict = Field(default_factory=dict)


class Document(BaseModel):
    """Model representing a PDF document."""
    document_id: str
    filename: str
    upload_timestamp: datetime
    total_pages: int
    total_chunks: int
    file_path: str
    metadata: dict = Field(default_factory=dict)


class RetrievedContext(BaseModel):
    """Model for retrieved context from vector store."""
    text: str
    document_id: str
    page_number: int
    relevance_score: float
