"""API routes for PPT Consolidator."""

from typing import List
import json

from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Path as PathParam
from fastapi.responses import FileResponse

from ppt_consolidator.api import schemas, file_handler
from ppt_consolidator.api.storage import StorageManager
from ppt_consolidator.tools import analyze, preview, consolidate

router = APIRouter(prefix="/api", tags=["consolidation"])


# ============================================================================
# Analyze Endpoint
# ============================================================================

@router.post("/analyze")
async def analyze_endpoint(
    files: List[UploadFile] = File(..., description="PowerPoint files to analyze"),
    goal: str = Form(..., description="Consolidation goal or context"),
):
    """
    Analyze and parse multiple PowerPoint files.
    
    Accepts .pptx files via multipart upload and returns a summary
    of deck content, slide counts, and titles.
    """
    try:
        # Extract and save files temporarily
        file_paths, temp_dir = await file_handler.extract_uploaded_files(files)
        
        try:
            # Run analysis
            result = analyze.analyze_presentations(file_paths, goal)
            
            # Transform result to match README's expected format
            total_decks = result["decks_analyzed"]
            total_slides = result["total_input_slides"]
            decks_list = []
            for deck_name, deck_data in result["per_deck_summary"].items():
                decks_list.append({
                    "filename": deck_name,
                    "slide_count": deck_data["total_slides"],
                    "titles": [s["title"] or "Untitled" for s in deck_data["slides"]]
                })
            
            return {
                "total_decks": total_decks,
                "total_slides": total_slides,
                "decks": decks_list,
            }
        
        finally:
            # Cleanup temp directory
            file_handler.cleanup_temp_directory(temp_dir)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# ============================================================================
# Preview Endpoint
# ============================================================================

@router.post("/preview")
async def preview_endpoint(
    files: List[UploadFile] = File(..., description="PowerPoint files to preview"),
    goal: str = Form(..., description="Consolidation goal or context"),
):
    """
    Preview merge structure and deduplication analysis.
    
    Shows slide order, which slides are duplicates, and source deck info
    without generating the final .pptx file.
    """
    try:
        # Extract and save files temporarily
        file_paths, temp_dir = await file_handler.extract_uploaded_files(files)
        
        try:
            # Run preview
            result = preview.preview_structure(file_paths, goal)
            
            # Transform to match README's expected format
            slide_order = []
            for i, item in enumerate(result["slide_order"]):
                slide_order.append({
                    "index": i,
                    "title": item["title"] or "Untitled",
                    "source_deck": item["source_deck"],
                    "is_duplicate": item["is_duplicate"],
                })
            
            return {
                "total_slides": result["total_slides_merged"],
                "unique_slides": result["unique_slides"],
                "duplicate_slides": result["duplicate_slides_found"],
                "source_decks": result["source_decks"],
                "slide_order": slide_order,
            }
        
        finally:
            # Cleanup temp directory
            file_handler.cleanup_temp_directory(temp_dir)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")


# ============================================================================
# Upload Endpoint
# ============================================================================

@router.post("/upload", response_model=schemas.UploadResponse)
async def upload_endpoint(
    files: List[UploadFile] = File(..., description="PowerPoint files to upload"),
):
    """
    Upload PowerPoint files to create a new consolidation session.
    
    Accepts .pptx files via drag-and-drop or file selection.
    Returns a session_id and file_ids for use in consolidation.
    """
    try:
        # Validate files
        for file in files:
            if not file_handler.validate_pptx_file(file.filename):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid file format: {file.filename}. Only .pptx files are supported."
                )
        
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        # Create session
        session_id = StorageManager.create_session()
        
        # Save files
        file_infos = []
        for file in files:
            content = await file.read()
            file_id = StorageManager.save_file(session_id, file.filename, content)
            file_infos.append(schemas.FileInfo(file_id=file_id, name=file.filename))
        
        return schemas.UploadResponse(
            session_id=session_id,
            files=file_infos,
            message=f"{len(file_infos)} files uploaded successfully",
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


# ============================================================================
# Consolidate Endpoint
# ============================================================================

@router.post("/consolidate", response_model=schemas.ConsolidateResponse)
async def consolidate_endpoint(
    session_id: str = Form(..., description="Session ID from upload"),
    goal: str = Form(..., description="Consolidation goal or context"),
    output_filename: str = Form(default="consolidated.pptx", description="Output filename"),
):
    """
    Consolidate presentations from an uploaded session.
    
    Processes all files in the session, performs deduplication,
    and returns consolidation summary with preview information.
    The consolidated file is ready for download.
    """
    try:
        # Get session files
        file_paths = StorageManager.get_file_paths(session_id)
        
        if not file_paths:
            raise HTTPException(
                status_code=400,
                detail=f"Session {session_id} has no files or does not exist"
            )
        
        # Get preview information
        preview_result = preview.preview_structure(file_paths, goal)
        if isinstance(preview_result, str):
            preview_result = json.loads(preview_result)
        
        # Consolidate presentations
        consolidate_result = consolidate.consolidate_presentations(
            file_paths,
            goal,
            output_dir=str(StorageManager._get_session_dir(session_id)),
            output_filename=output_filename,
        )
        
        if isinstance(consolidate_result, str):
            consolidate_result = json.loads(consolidate_result)
        
        # Save consolidated file path in session
        output_path = consolidate_result.get("output_path")
        if output_path:
            StorageManager.save_consolidated_file(session_id, output_path)
        
        # Extract slide order for preview
        slide_order = []
        if "slide_order" in preview_result:
            for item in preview_result["slide_order"][:20]:  # First 20 slides
                slide_order.append({
                    "index": item.get("merged_index", 0),
                    "title": item.get("title", "Untitled"),
                    "source_deck": item.get("source_deck", "N/A"),
                })
        
        preview_info = {
            "total_slides": preview_result.get("total_slides_merged", 0),
            "unique_slides": preview_result.get("unique_slides", 0),
            "duplicate_count": preview_result.get("duplicate_slides_found", 0),
            "slide_order": slide_order,
        }
        
        return schemas.ConsolidateResponse(
            success=consolidate_result.get("status") == "success",
            session_id=session_id,
            total_slides_in_output=consolidate_result.get("total_slides_in_output", 0),
            duplicate_slides_removed=consolidate_result.get("duplicate_slides_removed", 0),
            source_decks=consolidate_result.get("source_decks", []),
            preview=preview_info,
            message=consolidate_result.get("message", "Consolidation complete"),
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Consolidation failed: {str(e)}")


# ============================================================================
# Consolidate + Download Endpoint (direct)
# ============================================================================

@router.post("/consolidate/download")
async def consolidate_download_endpoint(
    files: List[UploadFile] = File(..., description="PowerPoint files to consolidate"),
    goal: str = Form(..., description="Consolidation goal or context"),
    filename: str = Form(default="consolidated.pptx", description="Output filename"),
):
    """
    Consolidate presentations and download the merged PPTX file directly.
    
    This endpoint takes uploaded files, runs consolidation, and returns
    the merged .pptx as a download attachment without requiring a separate
    download request.
    """
    try:
        # Extract and save files temporarily
        file_paths, temp_dir = await file_handler.extract_uploaded_files(files)
        
        try:
            # Run consolidation
            result = consolidate.consolidate_presentations(
                file_paths,
                goal,
                output_dir=temp_dir,
                output_filename=filename,
            )
            
            output_path = result.get("output_path")
            if not output_path:
                raise HTTPException(status_code=500, detail="No output file generated")
            
            # Return file as download
            return FileResponse(
                path=output_path,
                filename=filename,
                media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            )
        
        finally:
            # Cleanup temp directory will happen after response is sent,
            # but we'll leave it for now since FileResponse needs to read it
            pass
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Consolidation failed: {str(e)}")


# ============================================================================
# Download Endpoint (from session)
# ============================================================================

@router.get("/download/{session_id}")
async def download_endpoint(
    session_id: str = PathParam(..., description="Session ID from consolidation"),
):
    """
    Download the consolidated PPTX file from a session.
    
    Returns the merged presentation file for download.
    The file must be ready from a prior consolidation request.
    """
    try:
        # Get consolidated file
        try:
            consolidated_file = StorageManager.get_consolidated_file(session_id)
        except ValueError:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        if not consolidated_file:
            raise HTTPException(
                status_code=404,
                detail=f"No consolidated file found for session {session_id}. "
                       "Have you run consolidation yet?"
            )
        
        # Get output filename from session
        session_info = StorageManager.get_session_info(session_id)
        filename = f"consolidated_{session_id[:8]}.pptx"
        
        # Return file as download
        return FileResponse(
            path=consolidated_file,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


# ============================================================================
# Session Info Endpoint (optional, useful for debugging)
# ============================================================================

@router.get("/session/{session_id}")
async def session_info_endpoint(
    session_id: str = PathParam(..., description="Session ID to query"),
):
    """
    Get information about a session.
    
    Useful for debugging and verifying session state.
    """
    try:
        session_info = StorageManager.get_session_info(session_id)
        return {
            "success": True,
            "session": session_info,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session info: {str(e)}")
