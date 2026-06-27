"""Session and file storage management for PPT Consolidator API."""

import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta


class StorageManager:
    """Manages temporary file storage for upload sessions."""
    
    # Class-level storage directory
    _base_storage_dir: Optional[str] = None
    _sessions: Dict[str, dict] = {}  # session_id -> {files: [], created_at: datetime, ...}
    
    @classmethod
    def initialize(cls, base_dir: Optional[str] = None) -> str:
        """Initialize storage manager with a base directory."""
        if base_dir is None:
            base_dir = tempfile.gettempdir()
        
        cls._base_storage_dir = base_dir
        storage_path = Path(base_dir) / "ppt_consolidator_uploads"
        storage_path.mkdir(parents=True, exist_ok=True)
        
        return str(storage_path)
    
    @classmethod
    def create_session(cls) -> str:
        """Create a new upload session and return session ID."""
        session_id = str(uuid.uuid4())
        session_dir = cls._get_session_dir(session_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        
        cls._sessions[session_id] = {
            "created_at": datetime.now(),
            "files": {},  # file_id -> {original_name, path} mapping
            "consolidated": False,
            "consolidated_file": None,
        }
        
        return session_id
    
    @classmethod
    def _get_session_dir(cls, session_id: str) -> Path:
        """Get the directory for a session."""
        if cls._base_storage_dir is None:
            cls.initialize()
        
        return Path(cls._base_storage_dir) / "ppt_consolidator_uploads" / session_id
    
    @classmethod
    def save_file(cls, session_id: str, filename: str, content: bytes) -> str:
        """Save a file to a session and return the file ID."""
        if session_id not in cls._sessions:
            raise ValueError(f"Session {session_id} not found")
        
        # Sanitize filename
        safe_filename = Path(filename).name
        file_id = str(uuid.uuid4())
        
        session_dir = cls._get_session_dir(session_id)
        file_path = session_dir / f"{file_id}_{safe_filename}"
        file_path.write_bytes(content)
        
        cls._sessions[session_id]["files"][file_id] = {
            "original_name": safe_filename,
            "path": str(file_path),
        }
        
        return file_id
    
    @classmethod
    def get_session_files(cls, session_id: str) -> List[tuple]:
        """Get list of (file_id, original_name, path) tuples for a session."""
        if session_id not in cls._sessions:
            raise ValueError(f"Session {session_id} not found")
        
        files = []
        for file_id, file_info in cls._sessions[session_id]["files"].items():
            files.append((file_id, file_info["original_name"], file_info["path"]))
        
        return files
    
    @classmethod
    def get_file_paths(cls, session_id: str) -> List[str]:
        """Get list of file paths for a session."""
        return [path for _, _, path in cls.get_session_files(session_id)]
    
    @classmethod
    def save_consolidated_file(cls, session_id: str, file_path: str) -> None:
        """Mark a session as having a consolidated file."""
        if session_id not in cls._sessions:
            raise ValueError(f"Session {session_id} not found")
        
        cls._sessions[session_id]["consolidated"] = True
        cls._sessions[session_id]["consolidated_file"] = file_path
    
    @classmethod
    def get_consolidated_file(cls, session_id: str) -> Optional[str]:
        """Get the consolidated file path for a session."""
        if session_id not in cls._sessions:
            raise ValueError(f"Session {session_id} not found")
        
        return cls._sessions[session_id].get("consolidated_file")
    
    @classmethod
    def cleanup_session(cls, session_id: str) -> None:
        """Clean up a session and its files."""
        session_dir = cls._get_session_dir(session_id)
        
        if session_dir.exists():
            shutil.rmtree(session_dir, ignore_errors=True)
        
        if session_id in cls._sessions:
            del cls._sessions[session_id]
    
    @classmethod
    def cleanup_old_sessions(cls, max_age_hours: int = 24) -> None:
        """Clean up sessions older than max_age_hours."""
        now = datetime.now()
        old_sessions = []
        
        for session_id, session_info in list(cls._sessions.items()):
            created_at = session_info["created_at"]
            age = now - created_at
            
            if age > timedelta(hours=max_age_hours):
                old_sessions.append(session_id)
        
        for session_id in old_sessions:
            cls.cleanup_session(session_id)
    
    @classmethod
    def get_session_info(cls, session_id: str) -> dict:
        """Get info about a session."""
        if session_id not in cls._sessions:
            raise ValueError(f"Session {session_id} not found")
        
        session = cls._sessions[session_id]
        files = cls.get_session_files(session_id)
        
        return {
            "session_id": session_id,
            "created_at": session["created_at"].isoformat(),
            "file_count": len(files),
            "files": [{"file_id": fid, "name": name} for fid, name, _ in files],
            "consolidated": session["consolidated"],
        }
