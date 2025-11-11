"""API routers for PDF QA endpoints."""
import os
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.models import (
    UploadResponse,
    QueryRequest,
    QueryResponse,
    HealthResponse,
    ErrorResponse
)
from app.services import PDFService, VectorStoreService, LLMService
from app.utils import save_upload_file, read_file_content

# Initialize router
router = APIRouter()

# Initialize services (singleton pattern - will be created once)
pdf_service = PDFService()
vector_store_service = VectorStoreService()
llm_service = LLMService()


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF document",
    description="Upload a PDF file to be processed and indexed for querying"
)
async def upload_pdf(
    file: UploadFile = File(..., description="PDF file to upload")
) -> UploadResponse:
    """
    Upload and process a PDF document.
    
    - Validates file type and size
    - Extracts text and creates chunks
    - Generates embeddings and stores in vector database
    - Returns document metadata
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported"
        )
    
    # Validate file is not empty
    if file.size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty"
        )
    
    # Validate file size
    if file.size and file.size > settings.max_upload_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {settings.max_upload_size} bytes"
        )
    
    try:
        # Save uploaded file
        file_path = os.path.join(settings.upload_dir, file.filename)
        await save_upload_file(file, file_path)
        
        # Read file content for ID generation
        content = await read_file_content(file_path)
        
        # Process PDF
        document, chunks = await pdf_service.process_pdf(
            file_path=file_path,
            filename=file.filename,
            content=content
        )
        
        # Add chunks to vector store
        chunks_added = await vector_store_service.add_chunks(chunks)
        
        return UploadResponse(
            message="PDF uploaded and processed successfully",
            document_id=document.document_id,
            filename=document.filename,
            chunks_count=chunks_added if chunks_added > 0 else len(chunks)
        )
        
    except Exception as e:
        # Clean up file if processing failed
        if os.path.exists(file_path):
            os.remove(file_path)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process PDF: {str(e)}"
        )


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Query the uploaded documents",
    description="Ask questions about the uploaded PDF documents and get AI-generated answers"
)
async def query_documents(request: QueryRequest) -> QueryResponse:
    """
    Query uploaded documents with a question.
    
    - Searches for relevant context using semantic similarity
    - Generates answer using local LLM
    - Returns answer with supporting context
    """
    try:
        # Search for relevant contexts
        contexts = await vector_store_service.search(
            query=request.question,
            top_k=request.top_k
        )
        
        if not contexts:
            return QueryResponse(
                answer="I couldn't find any relevant information in the uploaded documents to answer your question.",
                context=[],
                document_ids=[]
            )
        
        # Generate answer using LLM
        answer = await llm_service.generate_answer(
            question=request.question,
            contexts=contexts
        )
        
        # Extract context texts and document IDs
        context_texts = [ctx.text for ctx in contexts]
        document_ids = list(set(ctx.document_id for ctx in contexts))
        
        return QueryResponse(
            answer=answer,
            context=context_texts,
            document_ids=document_ids
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process query: {str(e)}"
        )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check endpoint",
    description="Check the health status of the API and its dependencies"
)
async def health_check() -> HealthResponse:
    """
    Perform health check on the API and its dependencies.
    
    - Checks if Ollama LLM is available
    - Checks if vector database is accessible
    - Returns overall system status
    """
    try:
        # Check Ollama availability
        ollama_available = llm_service.check_availability()
        
        # Check vector database
        vector_db_available = True
        try:
            vector_store_service.get_collection_stats()
        except Exception:
            vector_db_available = False
        
        # Determine overall status
        overall_status = "healthy" if (ollama_available and vector_db_available) else "degraded"
        
        return HealthResponse(
            status=overall_status,
            version=settings.app_version,
            ollama_available=ollama_available,
            vector_db_available=vector_db_available
        )
        
    except Exception as e:
        return HealthResponse(
            status="unhealthy",
            version=settings.app_version,
            ollama_available=False,
            vector_db_available=False
        )
