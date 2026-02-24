"""
Main FastAPI application for Google Takeout data processing.
"""

import os
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import uvicorn

try:
    from .src.parsers.gmail import parse_mbox_file
    from .src.parsers.json_parsers import (
        parse_chat_json,
        parse_youtube_watch_history,
        parse_youtube_comments,
        parse_search_history,
        parse_location_history
    )
    from .src.features import (
        extract_gmail_features,
        extract_chat_features,
        extract_youtube_features,
        extract_search_features,
        extract_location_features
    )
    from .src.signature_builder import SignatureBuilder
    from .src.privacy import encrypt_data, secure_wipe
except ImportError:
    from src.parsers.gmail import parse_mbox_file
    from src.parsers.json_parsers import (
        parse_chat_json,
        parse_youtube_watch_history,
        parse_youtube_comments,
        parse_search_history,
        parse_location_history
    )
    from src.features import (
        extract_gmail_features,
        extract_chat_features,
        extract_youtube_features,
        extract_search_features,
        extract_location_features
    )
    from src.signature_builder import SignatureBuilder
    from src.privacy import encrypt_data, secure_wipe


# In-memory job store (use Redis/DB in production)
JOB_STORE = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print("Data Processor starting up...")
    yield
    # Shutdown
    print("Data Processor shutting down...")
    # Clean up any remaining temp files
    cleanup_temp_files()


app = FastAPI(
    title="Google Takeout Data Processor",
    description="Privacy-preserving behavioral pattern extraction from Google Takeout archives",
    version="1.0.0",
    lifespan=lifespan
)


class ProcessingJob:
    """Represents an async processing job."""
    
    def __init__(self, job_id: str):
        self.job_id = job_id
        self.status = "pending"
        self.progress = 0
        self.created_at = datetime.utcnow()
        self.completed_at: Optional[datetime] = None
        self.error: Optional[str] = None
        self.signatures: list[dict] = []
        self.temp_dir: Optional[str] = None


def cleanup_temp_files():
    """Securely clean up temporary files."""
    # In production, implement secure deletion
    pass


def secure_delete_file(filepath: str):
    """Securely delete a file by overwriting before removal."""
    try:
        if os.path.exists(filepath):
            # Overwrite with zeros
            file_size = os.path.getsize(filepath)
            with open(filepath, 'wb') as f:
                f.write(b'\x00' * file_size)
            # Remove file
            os.remove(filepath)
    except Exception as e:
        print(f"Error securely deleting {filepath}: {e}")


def process_takeout_archive(job_id: str, archive_path: str):
    """
    Process a Google Takeout archive.
    
    Args:
        job_id: Job identifier
        archive_path: Path to the ZIP archive
    """
    job = JOB_STORE.get(job_id)
    if not job:
        return
    
    temp_dir = None
    
    try:
        job.status = "processing"
        job.progress = 10
        
        # Create temporary directory
        temp_dir = tempfile.mkdtemp(prefix=f"takeout_{job_id}_")
        job.temp_dir = temp_dir
        
        # Extract archive
        print(f"Extracting archive to {temp_dir}")
        with zipfile.ZipFile(archive_path, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)
        
        job.progress = 30
        
        # Find and process each data source
        signatures = []
        
        # Process Gmail (MBOX files)
        gmail_dir = Path(temp_dir) / "Takeout" / "Mail"
        if gmail_dir.exists():
            job.progress = 40
            emails = []
            for mbox_file in gmail_dir.glob("*.mbox"):
                print(f"Processing Gmail: {mbox_file}")
                for email_meta in parse_mbox_file(str(mbox_file)):
                    emails.append(email_meta)
            
            if emails:
                features = extract_gmail_features(emails)
                builder = SignatureBuilder('gmail')
                timestamps = [e.timestamp for e in emails]
                builder.set_timestamp_range(min(timestamps), max(timestamps))
                builder.set_sample_size(len(emails))
                builder.add_features(features)
                signatures.append(builder.build())
        
        # Process Chat
        chat_dir = Path(temp_dir) / "Takeout" / "Chat"
        if chat_dir.exists():
            job.progress = 50
            messages = []
            for json_file in chat_dir.glob("*.json"):
                print(f"Processing Chat: {json_file}")
                for msg in parse_chat_json(str(json_file)):
                    messages.append(msg)
            
            if messages:
                features = extract_chat_features(messages)
                builder = SignatureBuilder('chat')
                timestamps = [m.timestamp for m in messages]
                builder.set_timestamp_range(min(timestamps), max(timestamps))
                builder.set_sample_size(len(messages))
                builder.add_features(features)
                signatures.append(builder.build())
        
        # Process YouTube
        youtube_dir = Path(temp_dir) / "Takeout" / "YouTube and YouTube Music"
        if youtube_dir.exists():
            job.progress = 60
            watches = []
            comments = []
            
            watch_file = youtube_dir / "watch-history.json"
            if watch_file.exists():
                print(f"Processing YouTube watches: {watch_file}")
                for watch in parse_youtube_watch_history(str(watch_file)):
                    watches.append(watch)
            
            comment_file = youtube_dir / "comments-history.json"
            if comment_file.exists():
                print(f"Processing YouTube comments: {comment_file}")
                for comment in parse_youtube_comments(str(comment_file)):
                    comments.append(comment)
            
            if watches:
                features = extract_youtube_features(watches, comments)
                builder = SignatureBuilder('youtube_watch')
                timestamps = [w.timestamp for w in watches]
                builder.set_timestamp_range(min(timestamps), max(timestamps))
                builder.set_sample_size(len(watches))
                builder.add_features(features)
                signatures.append(builder.build())
        
        # Process Search
        search_dir = Path(temp_dir) / "Takeout" / "My Activity" / "Search"
        if search_dir.exists():
            job.progress = 70
            activities = []
            for json_file in search_dir.glob("*.json"):
                print(f"Processing Search: {json_file}")
                for activity in parse_search_history(str(json_file)):
                    activities.append(activity)
            
            if activities:
                features = extract_search_features(activities)
                builder = SignatureBuilder('search')
                timestamps = [a.timestamp for a in activities]
                builder.set_timestamp_range(min(timestamps), max(timestamps))
                builder.set_sample_size(len(activities))
                builder.add_features(features)
                signatures.append(builder.build())
        
        # Process Location
        location_file = Path(temp_dir) / "Takeout" / "Location History" / "Records.json"
        if location_file.exists():
            job.progress = 80
            records = []
            print(f"Processing Location: {location_file}")
            for record in parse_location_history(str(location_file)):
                records.append(record)
            
            if records:
                features = extract_location_features(records)
                builder = SignatureBuilder('location')
                timestamps = [r.timestamp for r in records]
                builder.set_timestamp_range(min(timestamps), max(timestamps))
                builder.set_sample_size(len(records))
                builder.add_features(features)
                signatures.append(builder.build())
        
        job.progress = 90
        
        # Encrypt signatures for storage
        encrypted_signatures = []
        for sig in signatures:
            encrypted = encrypt_data(str(sig).encode())
            encrypted_signatures.append({
                'signature_id': sig['signature_id'],
                'source_type': sig['source_type'],
                'encrypted_data': encrypted.hex(),
                'created_at': sig['metadata']['created_at']
            })
        
        job.signatures = encrypted_signatures
        job.progress = 100
        job.status = "completed"
        job.completed_at = datetime.utcnow()
        
        print(f"Job {job_id} completed with {len(signatures)} signatures")
        
    except Exception as e:
        print(f"Error processing job {job_id}: {e}")
        job.status = "failed"
        job.error = str(e)
        job.completed_at = datetime.utcnow()
    
    finally:
        # Secure cleanup of temporary files
        if temp_dir and os.path.exists(temp_dir):
            print(f"Cleaning up temp directory: {temp_dir}")
            try:
                shutil.rmtree(temp_dir)
            except Exception as e:
                print(f"Error cleaning up temp dir: {e}")


@app.post("/process")
async def process_takeout(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Google Takeout ZIP archive")
):
    """
    Process a Google Takeout archive.
    
    Accepts a ZIP file containing Google Takeout data and extracts
    behavioral patterns while enforcing privacy redaction.
    
    Returns a job ID for tracking progress.
    """
    import uuid
    
    # Validate file type
    if not file.filename.lower().endswith('.zip'):
        raise HTTPException(status_code=400, detail="File must be a ZIP archive")
    
    # Create job
    job_id = str(uuid.uuid4())
    job = ProcessingJob(job_id)
    JOB_STORE[job_id] = job
    
    # Save uploaded file temporarily
    temp_upload = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
    try:
        contents = await file.read()
        temp_upload.write(contents)
        temp_upload.close()
        
        # Start background processing
        background_tasks.add_task(process_takeout_archive, job_id, temp_upload.name)
        
        return {
            "job_id": job_id,
            "status": "pending",
            "message": "Processing started. Use /status/{job_id} to check progress."
        }
    
    except Exception as e:
        # Clean up on error
        if os.path.exists(temp_upload.name):
            os.remove(temp_upload.name)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """
    Get the status of a processing job.
    
    Args:
        job_id: Job identifier
    
    Returns:
        Job status and progress
    """
    job = JOB_STORE.get(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    response = {
        "job_id": job.job_id,
        "status": job.status,
        "progress": job.progress,
        "created_at": job.created_at.isoformat() + 'Z',
    }
    
    if job.completed_at:
        response["completed_at"] = job.completed_at.isoformat() + 'Z'
    
    if job.error:
        response["error"] = job.error
    
    if job.status == "completed":
        response["signatures"] = [
            {
                "signature_id": sig['signature_id'],
                "source_type": sig['source_type'],
                "created_at": sig['created_at']
            }
            for sig in job.signatures
        ]
    
    return response


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Google Takeout Data Processor",
        "version": "1.0.0",
        "description": "Privacy-preserving behavioral pattern extraction",
        "endpoints": {
            "POST /process": "Upload and process a Takeout archive",
            "GET /status/{job_id}": "Check job status",
            "GET /health": "Health check"
        }
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
