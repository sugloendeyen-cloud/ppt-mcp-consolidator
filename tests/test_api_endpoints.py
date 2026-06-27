"""Tests for API endpoints."""

import json
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ppt_consolidator.app import app


client = TestClient(app)


@pytest.fixture
def sample_pptx_files(fixtures_dir):
    """Get sample PPTX files from fixtures."""
    # Create minimal PPTX files for testing
    # In real tests, use actual sample files from samples/ directory
    pptx_files = []
    samples_dir = Path(__file__).parent.parent / "samples"
    
    if samples_dir.exists():
        pptx_files = list(samples_dir.glob("*.pptx"))
    
    return pptx_files


def test_health_check():
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_endpoint():
    """Test the root endpoint returns HTML."""
    response = client.get("/")
    assert response.status_code == 200
    assert "PPT Consolidator" in response.text
    assert "html" in response.text.lower()


def test_upload_missing_files():
    """Test upload endpoint without files."""
    response = client.post("/api/upload")
    # FastAPI returns 422 for missing required file parameter
    assert response.status_code in [400, 422]


def test_upload_invalid_file_format():
    """Test upload endpoint with invalid file format."""
    # Create a non-PPTX file
    invalid_file = ("test.txt", BytesIO(b"This is not a PPTX"), "text/plain")
    
    response = client.post(
        "/api/upload",
        files={"files": invalid_file},
    )
    assert response.status_code == 400
    assert "Invalid file format" in response.json()["detail"]


def test_consolidate_missing_session():
    """Test consolidate endpoint with missing session."""
    response = client.post(
        "/api/consolidate",
        data={
            "session_id": "nonexistent-session-id",
            "goal": "Test goal",
        },
    )
    assert response.status_code == 400


def test_download_missing_session():
    """Test download endpoint with missing session."""
    response = client.get("/api/download/nonexistent-session-id")
    assert response.status_code == 404


def test_session_info_missing():
    """Test session info endpoint with missing session."""
    response = client.get("/api/session/nonexistent-session-id")
    assert response.status_code == 404


def test_openapi_docs():
    """Test that OpenAPI docs are available."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger-ui" in response.text.lower()


def test_redoc():
    """Test that ReDoc docs are available."""
    response = client.get("/redoc")
    assert response.status_code == 200


def test_openapi_schema():
    """Test that OpenAPI schema is available."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "PPT Consolidator"
    assert "paths" in schema
    # Check that our endpoints are documented
    assert "/api/upload" in schema["paths"]
    assert "/api/consolidate" in schema["paths"]
    assert "/api/download/{session_id}" in schema["paths"]
    assert "/api/session/{session_id}" in schema["paths"]


# NOTE: Full integration tests with real PPTX files would require
# sample files in the samples/ directory. These tests verify
# API structure and error handling. See test_tools.py for
# full pipeline testing with actual PPTX files.
