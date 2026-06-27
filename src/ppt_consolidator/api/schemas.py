"""API request and response schemas for PPT Consolidator."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Upload Endpoint Models
# ============================================================================

class FileInfo(BaseModel):
    """Info about an uploaded file."""
    file_id: str = Field(description="Unique file identifier")
    name: str = Field(description="Original filename")


class UploadResponse(BaseModel):
    """Response from file upload endpoint."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "files": [
                    {"file_id": "550e8400-e29b-41d4-a716-446655440001", "name": "deck1.pptx"},
                    {"file_id": "550e8400-e29b-41d4-a716-446655440002", "name": "deck2.pptx"}
                ],
                "message": "2 files uploaded successfully"
            }
        }
    )
    
    session_id: str = Field(description="Session ID for tracking uploaded files")
    files: List[FileInfo] = Field(description="List of uploaded files with IDs")
    message: str = Field(description="Upload status message")


# ============================================================================
# Consolidate Endpoint Models
# ============================================================================

class ConsolidateRequest(BaseModel):
    """Request model for consolidate endpoint."""
    session_id: str = Field(description="Session ID from upload")
    goal: str = Field(description="Consolidation goal or context")
    output_filename: str = Field(default="consolidated.pptx", description="Output filename")


class ConsolidateResponse(BaseModel):
    """Response model for consolidate endpoint."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "total_slides_in_output": 24,
                "duplicate_slides_removed": 3,
                "source_decks": ["deck1.pptx", "deck2.pptx"],
                "preview": {
                    "total_slides": 25,
                    "unique_slides": 22,
                    "duplicate_count": 3,
                    "slide_order": [
                        {"index": 0, "title": "Cover", "source_deck": "N/A"},
                        {"index": 1, "title": "Slide 1", "source_deck": "deck1.pptx"}
                    ]
                },
                "message": "Successfully consolidated 2 decks"
            }
        }
    )
    
    success: bool = Field(description="Whether consolidation was successful")
    session_id: str = Field(description="Session ID")
    total_slides_in_output: int = Field(description="Number of slides in output deck")
    duplicate_slides_removed: int = Field(description="Number of duplicate slides removed")
    source_decks: List[str] = Field(description="List of source deck names")
    preview: dict = Field(description="Preview information including slide order")
    message: str = Field(description="Success message")


# ============================================================================
# Error Models
# ============================================================================

class ErrorResponse(BaseModel):
    """Standard error response."""
    
    success: bool = Field(default=False, description="Always False for errors")
    error: str = Field(description="Error message")
    detail: Optional[str] = Field(default=None, description="Detailed error information")
