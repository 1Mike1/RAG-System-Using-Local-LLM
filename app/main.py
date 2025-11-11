"""Main FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import router

# Initialize FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A local LLM-powered PDF Question Answering API using FastAPI and Ollama",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router, prefix="/api/v1", tags=["PDF QA"])


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/v1/health"
    }


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    print(f"Starting {settings.app_name} v{settings.app_version}")
    print(f"Ollama Model: {settings.ollama_model}")
    print(f"Ollama URL: {settings.ollama_base_url}")
    print(f"Upload Directory: {settings.upload_dir}")
    print(f"Vector DB Path: {settings.vector_db_path}")
    
    # Preload the LLM model in background to avoid slow first query
    import asyncio
    from app.services.llm_service import LLMService
    
    async def preload_in_background():
        """Preload model without blocking startup."""
        llm_service = LLMService()
        await asyncio.to_thread(llm_service.preload_model)
    
    # Start preloading in background
    asyncio.create_task(preload_in_background())


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print(f"Shutting down {settings.app_name}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
