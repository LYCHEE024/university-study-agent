"""Upload endpoint for Magic Learning."""

import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.db.base import SessionLocal
from app.db.models import UploadedFile

router = APIRouter()

UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class UploadResponse(BaseModel):
    upload_id: str
    filename: str
    file_size: int


class UploadInfoResponse(BaseModel):
    upload_id: str
    filename: str
    file_type: Optional[str]
    total_slides: Optional[int]
    status: str


def get_pdf_page_count(file_path: str) -> int:
    """Get page count from PDF file"""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        count = doc.page_count
        doc.close()
        return count
    except Exception:
        return 0


def get_pptx_slide_count(file_path: str) -> int:
    """Get slide count from PPTX file"""
    try:
        from pptx import Presentation
        prs = Presentation(file_path)
        return len(prs.slides)
    except Exception:
        return 0


@router.get("/upload/{upload_id}/info", response_model=UploadInfoResponse)
async def get_upload_info(upload_id: str):
    """
    Get information about an uploaded file, including page/slide count.
    Used to check if user has enough page balance before generation.
    """
    db = SessionLocal()
    try:
        upload = db.query(UploadedFile).filter(UploadedFile.upload_id == upload_id).first()
        if not upload:
            raise HTTPException(status_code=404, detail="Upload not found")

        # Get page/slide count if not already stored
        total_slides = upload.total_slides
        if total_slides is None or total_slides == 0:
            file_path = upload.file_path
            if os.path.exists(file_path):
                if upload.file_type == 'pdf':
                    total_slides = get_pdf_page_count(file_path)
                elif upload.file_type in ['ppt', 'pptx']:
                    total_slides = get_pptx_slide_count(file_path)

                # Update database with page count
                if total_slides:
                    upload.total_slides = total_slides
                    db.commit()

        return UploadInfoResponse(
            upload_id=upload.upload_id,
            filename=upload.filename,
            file_type=upload.file_type,
            total_slides=total_slides,
            status=upload.status
        )
    finally:
        db.close()


@router.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a PPT/PDF file.
    Returns upload_id for later generation.
    """
    # Validate file type
    if not file.filename.endswith(('.ppt', '.pptx', '.pdf')):
        raise HTTPException(status_code=400, detail="Only PPT/PDF files allowed")

    # Generate upload ID
    upload_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    file_type = file_extension.replace('.', '')
    file_path = os.path.join(UPLOAD_DIR, f"{upload_id}{file_extension}")

    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    file_size = os.path.getsize(file_path)

    # Create database record
    db = SessionLocal()
    try:
        db_upload = UploadedFile(
            upload_id=upload_id,
            filename=file.filename,
            file_path=file_path,
            file_type=file_type,
            status="completed",  # Mark as completed immediately
            uploaded_at=datetime.utcnow(),
            processed_at=datetime.utcnow()
        )
        db.add(db_upload)
        db.commit()
    except Exception as e:
        db.rollback()
        # Clean up file if database insert fails
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to create database record: {str(e)}")
    finally:
        db.close()

    return UploadResponse(
        upload_id=upload_id,
        filename=file.filename,
        file_size=file_size
    )
