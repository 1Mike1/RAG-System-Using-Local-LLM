"""PDF processing service for text extraction and chunking."""
import os
import hashlib
from typing import List, Tuple
from datetime import datetime
import fitz  # PyMuPDF
from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.config import settings
from app.models.document import Document, DocumentChunk


class PDFService:
    """Service for handling PDF document processing."""
    
    def __init__(self):
        """Initialize PDF service with text splitter."""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def generate_document_id(self, filename: str, content: bytes) -> str:
        """
        Generate a unique document ID based on filename and content hash.
        
        Args:
            filename: Name of the PDF file
            content: Binary content of the PDF
            
        Returns:
            Unique document ID
        """
        content_hash = hashlib.sha256(content).hexdigest()[:16]
        return f"{filename.replace('.pdf', '')}_{content_hash}"
    
    async def extract_text_from_pdf(self, file_path: str) -> List[Tuple[int, str]]:
        """
        Extract text from PDF file page by page.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            List of tuples (page_number, text_content)
            
        Raises:
            Exception: If PDF cannot be read or processed
        """
        try:
            doc = fitz.open(file_path)
            pages_text = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                pages_text.append((page_num + 1, text))  # 1-indexed page numbers
            
            doc.close()
            return pages_text
            
        except Exception as e:
            raise Exception(f"Failed to extract text from PDF: {str(e)}")
    
    def chunk_text(
        self,
        pages_text: List[Tuple[int, str]],
        document_id: str
    ) -> List[DocumentChunk]:
        """
        Split extracted text into chunks for better retrieval.
        
        Args:
            pages_text: List of (page_number, text) tuples
            document_id: Unique identifier for the document
            
        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        chunk_global_index = 0
        
        for page_num, text in pages_text:
            # Skip empty pages
            if not text.strip():
                continue
            
            # Split text into chunks
            page_chunks = self.text_splitter.split_text(text)
            
            for chunk_text in page_chunks:
                chunk = DocumentChunk(
                    chunk_id=f"{document_id}_chunk_{chunk_global_index}",
                    document_id=document_id,
                    text=chunk_text,
                    page_number=page_num,
                    chunk_index=chunk_global_index,
                    metadata={
                        "page": page_num,
                        "length": len(chunk_text)
                    }
                )
                chunks.append(chunk)
                chunk_global_index += 1
        
        return chunks
    
    async def process_pdf(
        self,
        file_path: str,
        filename: str,
        content: bytes
    ) -> Tuple[Document, List[DocumentChunk]]:
        """
        Process a PDF file: extract text and create chunks.
        
        Args:
            file_path: Path to the saved PDF file
            filename: Original filename
            content: Binary content of the PDF
            
        Returns:
            Tuple of (Document, List[DocumentChunk])
        """
        # Generate unique document ID
        document_id = self.generate_document_id(filename, content)
        
        # Extract text from PDF
        pages_text = await self.extract_text_from_pdf(file_path)
        total_pages = len(pages_text)
        
        # Create chunks
        chunks = self.chunk_text(pages_text, document_id)
        
        # Create document metadata
        document = Document(
            document_id=document_id,
            filename=filename,
            upload_timestamp=datetime.now(),
            total_pages=total_pages,
            total_chunks=len(chunks),
            file_path=file_path,
            metadata={
                "size_bytes": len(content),
                "total_pages": total_pages
            }
        )
        
        return document, chunks
