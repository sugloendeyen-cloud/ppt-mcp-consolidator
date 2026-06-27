"""File upload handling for PPT Consolidator API."""

import os
import shutil
import tempfile
from pathlib import Path
from typing import List

from fastapi import File, UploadFile


def validate_pptx_file(filename: str) -> bool:
    """Validate that a file is a .pptx file."""
    return filename.lower().endswith(".pptx")


async def extract_uploaded_files(files: List[UploadFile]) -> tuple[List[str], str]:
    """
    Extract uploaded files to a temporary directory.
    
    Args:
        files: List of uploaded files
        
    Returns:
        Tuple of (file_paths, temp_dir_path)
        
    Raises:
        ValueError: If any file is not a .pptx file
    """
    # Validate all files first
    for file in files:
        if not validate_pptx_file(file.filename):
            raise ValueError(f"Invalid file format: {file.filename}. Only .pptx files are supported.")
    
    # Create temp directory
    temp_dir = tempfile.mkdtemp(prefix="ppt_consolidator_")
    file_paths = []
    
    try:
        # Save all files
        for file in files:
            file_path = Path(temp_dir) / file.filename
            content = await file.read()
            file_path.write_bytes(content)
            file_paths.append(str(file_path))
        
        return file_paths, temp_dir
    
    except Exception as e:
        # Cleanup on error
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        raise e


def cleanup_temp_directory(temp_dir: str) -> None:
    """
    Clean up temporary directory.
    
    Args:
        temp_dir: Path to temporary directory
    """
    if temp_dir and os.path.exists(temp_dir):
        shutil.rmtree(temp_dir, ignore_errors=True)
