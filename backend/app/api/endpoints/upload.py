"""
Upload endpoint - Handle PPT and PDF file uploads and processing
"""
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pathlib import Path
import uuid
import shutil
from datetime import datetime
from typing import Optional

from app.db.base import get_db
from app.db.models import UploadedFile, User
from app.models.responses import UploadResponse, ProcessingStatusResponse
from app.services.ppt_processor import PPTProcessor
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.oss_service import oss_service
from app.core.config import settings
from app.auth.dependencies import get_current_user_optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["upload"])

# Use absolute path from settings (never relative to cwd)
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def process_ppt_file(upload_id: str, file_path: str, filename: str):
    """
    Background task to process PPT or PDF file with OCR
    """
    from app.db.base import SessionLocal
    db = SessionLocal()

    try:
        # Get upload record
        upload_record = db.query(UploadedFile).filter(
            UploadedFile.upload_id == upload_id
        ).first()

        if not upload_record:
            logger.error(f"Upload record not found: {upload_id}")
            return

        # Initialize services
        ocr_service = OCRService()

        # Detect file type and use appropriate processor
        file_extension = Path(file_path).suffix.lower()

        # Convert Word documents to PDF so they enter the existing PDF pipeline
        if file_extension in ('.doc', '.docx'):
            import subprocess, tempfile, os, shutil as _shutil
            soffice = _shutil.which('libreoffice') or _shutil.which('soffice')
            if not soffice:
                raise RuntimeError("LibreOffice (soffice) not found; cannot convert Word document")
            tmp_dir = tempfile.mkdtemp()
            subprocess.run(
                [soffice, '--headless', '--convert-to', 'pdf', '--outdir', tmp_dir, file_path],
                check=True, capture_output=True, timeout=180
            )
            converted = os.path.join(tmp_dir, Path(file_path).stem + '.pdf')
            if not os.path.exists(converted):
                raise RuntimeError(f"LibreOffice produced no PDF for {file_path}")
            logger.info(f"Converted Word document to PDF: {converted}")
            file_path = converted
            file_extension = '.pdf'

        if file_extension == '.pdf':
            logger.info(f"Processing PDF: {filename}")
            processor = PDFProcessor(ocr_service=ocr_service)
            result = processor.process_pdf(file_path)
        else:
            logger.info(f"Processing PPT: {filename}")
            # Convert legacy .ppt to .pptx using LibreOffice if needed
            if file_path.endswith('.ppt'):
                import subprocess, tempfile, os
                tmp_dir = tempfile.mkdtemp()
                try:
                    subprocess.run(
                        ['libreoffice', '--headless', '--convert-to', 'pptx', '--outdir', tmp_dir, file_path],
                        check=True, capture_output=True, timeout=120
                    )
                    converted = os.path.join(tmp_dir, os.path.basename(file_path).replace('.ppt', '.pptx'))
                    if os.path.exists(converted):
                        logger.info(f"Converted .ppt to .pptx: {converted}")
                        file_path = converted
                    else:
                        logger.warning(f"LibreOffice conversion produced no output, using original")
                except Exception as conv_err:
                    logger.warning(f"LibreOffice conversion failed: {conv_err}, trying original")
            processor = PPTProcessor(ocr_service=ocr_service)
            result = processor.process_ppt(file_path)
        
        # Update database with results
        upload_record.status = "completed"
        upload_record.total_slides = result['summary']['total_slides']
        upload_record.total_images = result['summary']['total_images']
        upload_record.total_text_length = result['summary']['total_characters']
        upload_record.language = result['summary'].get('language', 'en')
        upload_record.processed_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"✅ Processing completed for {filename}")
        logger.info(f"  - Slides: {result['summary']['total_slides']}")
        logger.info(f"  - Images: {result['summary']['total_images']}")
        logger.info(f"  - Characters: {result['summary']['total_characters']}")
        
    except Exception as e:
        logger.error(f"Error processing {filename}: {str(e)}")

        # Fallback: try to at least get page count so generation can still work
        if upload_record:
            try:
                import fitz
                doc = fitz.open(file_path)
                page_count = len(doc)
                doc.close()
                upload_record.status = "completed"
                upload_record.total_slides = page_count
                upload_record.error_message = f"OCR failed but page count extracted: {str(e)}"
                upload_record.processed_at = datetime.utcnow()
                db.commit()
                logger.info(f"Fallback: got {page_count} pages for {filename} despite OCR failure")
            except Exception as fallback_err:
                logger.error(f"Fallback page count also failed: {fallback_err}")
                upload_record.status = "failed"
                upload_record.error_message = str(e)
                db.commit()
    
    finally:
        db.close()


@router.post("/ppt", response_model=UploadResponse)
async def upload_ppt(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """
    Upload a PowerPoint or PDF file for processing

    - Accepts .ppt, .pptx, .pdf, .doc, .docx files
    - Processes slides/pages with OCR for image text extraction
    - Returns upload_id for tracking
    - Associates upload with user if authenticated
    """
    # Validate file extension
    if not file.filename.lower().endswith(('.ppt', '.pptx', '.pdf', '.doc', '.docx')):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Supported: .ppt, .pptx, .pdf, .doc, .docx."
        )
    
    # Generate unique upload ID
    upload_id = str(uuid.uuid4())
    
    # Save file to disk
    file_extension = Path(file.filename).suffix
    saved_filename = f"{upload_id}{file_extension}"
    file_path = UPLOAD_DIR / saved_filename
    
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"File saved: {file_path}")

        # Sync to OSS if enabled
        oss_key = f"uploads/{saved_filename}"
        if oss_service.sync_local_to_oss(str(file_path), oss_key):
            logger.info(f"File synced to OSS: {oss_key}")

    except Exception as e:
        logger.error(f"Error saving file: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to save uploaded file")
    
    # Create database record
    upload_record = UploadedFile(
        upload_id=upload_id,
        user_id=current_user.id if current_user else None,
        filename=file.filename,
        file_path=str(file_path),
        file_type=file_extension[1:],  # 'pdf', 'pptx', or 'ppt'
        status="processing",
        uploaded_at=datetime.utcnow()
    )
    
    try:
        db.add(upload_record)
        db.commit()
        db.refresh(upload_record)
        
        logger.info(f"Database record created: {upload_id}")
        
    except Exception as e:
        logger.error(f"Database error: {str(e)}")
        # Clean up file if database fails
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Failed to create upload record")
    
    # Add background processing task
    background_tasks.add_task(
        process_ppt_file,
        upload_id=upload_id,
        file_path=str(file_path),
        filename=file.filename
    )
    
    logger.info(f"Background processing started for {upload_id}")
    
    return UploadResponse(
        upload_id=upload_id,
        filename=file.filename,
        status="processing",
        message="File uploaded successfully. Processing in background."
    )


@router.get("/{upload_id}/status", response_model=ProcessingStatusResponse)
async def get_upload_status(
    upload_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """
    Get processing status of an uploaded file

    Returns current status and metadata after processing completes
    Verifies ownership if user is authenticated
    """
    upload_record = db.query(UploadedFile).filter(
        UploadedFile.upload_id == upload_id
    ).first()

    if not upload_record:
        raise HTTPException(
            status_code=404,
            detail=f"Upload ID not found: {upload_id}"
        )

    # Verify ownership if user is authenticated
    if current_user and upload_record.user_id and upload_record.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to access this upload"
        )
    
    response = ProcessingStatusResponse(
        upload_id=upload_record.upload_id,
        status=upload_record.status,
        total_slides=upload_record.total_slides,
        total_images=upload_record.total_images,
        total_text_length=upload_record.total_text_length,
        language=upload_record.language,
        error=upload_record.error_message
    )
    
    # Add progress message based on status
    if upload_record.status == "processing":
        response.progress = "Processing slides and extracting text with OCR..."
    elif upload_record.status == "completed":
        response.progress = "Processing completed successfully"
    elif upload_record.status == "failed":
        response.progress = "Processing failed"
    
    return response
