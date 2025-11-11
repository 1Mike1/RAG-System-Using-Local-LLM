"""Utility functions for file operations."""
import os
import aiofiles
from typing import BinaryIO
from fastapi import UploadFile


async def save_upload_file(upload_file: UploadFile, destination: str) -> int:
    """
    Save an uploaded file to disk asynchronously.
    
    Args:
        upload_file: FastAPI UploadFile object
        destination: Path where file should be saved
        
    Returns:
        Number of bytes written
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    
    # Save file
    async with aiofiles.open(destination, 'wb') as out_file:
        content = await upload_file.read()
        await out_file.write(content)
        return len(content)


async def read_file_content(file_path: str) -> bytes:
    """
    Read file content asynchronously.
    
    Args:
        file_path: Path to the file
        
    Returns:
        File content as bytes
    """
    async with aiofiles.open(file_path, 'rb') as in_file:
        content = await in_file.read()
        return content
