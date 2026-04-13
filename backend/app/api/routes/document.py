"""Document retrieval endpoint for Magic Learning."""

import os
import json
import glob
import fitz  # PyMuPDF
import base64
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.services.pdf_extractor_service import PDFExtractorService
from app.db.base import get_db
from app.db.models import User, ComprehensiveLearningDoc
from app.auth.dependencies import get_current_user_optional

router = APIRouter()

DATA_DIR = "data/comprehensive_learning"
UPLOADS_DIR = "data/uploads"

# Initialize PDF extractor
pdf_extractor = PDFExtractorService()


class DocumentResponse(BaseModel):
    doc_id: str
    content: str
    metadata: dict


class DocumentListItem(BaseModel):
    doc_id: str
    upload_id: str
    filename: str
    subject: str
    week_number: int
    total_pages: int
    coverage_percentage: float
    created_at: str
    type: str


class DocumentListResponse(BaseModel):
    documents: List[DocumentListItem]


class OriginalPageResponse(BaseModel):
    page_number: int
    text: str
    tables: list
    success: bool
    error: str = None


@router.get("/documents/list", response_model=DocumentListResponse)
async def list_documents(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """List all generated documents (filtered by user if authenticated)"""
    documents = []

    # Find all JSON files in the comprehensive learning directory
    json_files = glob.glob(os.path.join(DATA_DIR, "*-comp-*.json"))

    for json_file in json_files:
        try:
            # Skip coverage and quality report files
            if json_file.endswith("_coverage.json") or json_file.endswith("_quality_report.json"):
                continue

            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Extract doc_id from filename
            doc_id = os.path.basename(json_file).replace(".json", "")

            # Check ownership if user is authenticated
            if current_user:
                doc_record = db.query(ComprehensiveLearningDoc).filter(
                    ComprehensiveLearningDoc.doc_id == doc_id
                ).first()
                # Skip if document belongs to another user
                if doc_record and doc_record.user_id and doc_record.user_id != current_user.id:
                    continue

            # Determine type (bilingual or english)
            doc_type = "bilingual" if "bilingual" in doc_id else "english"

            # Extract upload_id (remove prefix)
            upload_id = doc_id.replace("bilingual-comp-", "").replace("english-comp-", "")

            # Get coverage data if available
            coverage_file = json_file.replace(".json", "_coverage.json")
            coverage_percentage = 0.0
            if os.path.exists(coverage_file):
                with open(coverage_file, "r", encoding="utf-8") as f:
                    coverage_data = json.load(f)
                    coverage_percentage = coverage_data.get("overall_coverage", 0.0)

            # Get file creation time
            created_at = datetime.fromtimestamp(os.path.getctime(json_file)).isoformat()

            # Extract metadata from JSON
            subject = data.get("subject", "Unknown Subject")
            week_number = data.get("week_number", 0)
            total_pages = data.get("total_pages", 0)
            filename = data.get("filename", "Unknown")

            documents.append(DocumentListItem(
                doc_id=doc_id,
                upload_id=upload_id,
                filename=filename,
                subject=subject,
                week_number=week_number,
                total_pages=total_pages,
                coverage_percentage=coverage_percentage,
                created_at=created_at,
                type=doc_type
            ))
        except Exception as e:
            # Skip files that can't be parsed
            print(f"Error parsing {json_file}: {e}")
            continue

    # Sort by creation date (newest first)
    documents.sort(key=lambda x: x.created_at, reverse=True)

    return DocumentListResponse(documents=documents)


@router.get("/document/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Get document content by ID (verifies ownership if authenticated)"""
    # Verify ownership if user is authenticated
    if current_user:
        doc_record = db.query(ComprehensiveLearningDoc).filter(
            ComprehensiveLearningDoc.doc_id == doc_id
        ).first()
        if doc_record and doc_record.user_id and doc_record.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You don't have permission to access this document"
            )

    # Try to find the markdown file
    md_file = os.path.join(DATA_DIR, f"{doc_id}.md")
    json_file = os.path.join(DATA_DIR, f"{doc_id}.json")
    coverage_file = os.path.join(DATA_DIR, f"{doc_id}_coverage.json")

    if not os.path.exists(md_file):
        # Fallback: try to regenerate markdown from JSON
        if os.path.exists(json_file):
            with open(json_file, "r", encoding="utf-8") as f:
                json_data = json.load(f)
            # Generate markdown with proper ## Page N: headers
            md_lines = []
            metadata_doc = json_data.get('metadata', {})
            md_lines.append(f"# {metadata_doc.get('subject', 'Document')}")
            md_lines.append("")
            prerequisites = json_data.get('prerequisites', '')
            if prerequisites:
                md_lines.append(prerequisites)
                md_lines.append("")
            for page in json_data.get('pages', []):
                page_num = page.get('page_number', 0)
                title = page.get('title', f'Page {page_num}')
                md_lines.append(f"## Page {page_num}: {title}")
                md_lines.append("")
                md_lines.append(page.get('content', ''))
                md_lines.append("")
                md_lines.append("---")
                md_lines.append("")
            content = "\n".join(md_lines)
            # Save for future requests
            try:
                with open(md_file, 'w', encoding='utf-8') as f:
                    f.write(content)
            except Exception:
                pass
        else:
            raise HTTPException(status_code=404, detail="Document not found")

    # Read markdown content
    with open(md_file, "r", encoding="utf-8") as f:
        content = f.read()

    # Read metadata if available
    metadata = {}
    if os.path.exists(json_file):
        with open(json_file, "r", encoding="utf-8") as f:
            metadata = json.load(f)

    if os.path.exists(coverage_file):
        with open(coverage_file, "r", encoding="utf-8") as f:
            coverage_data = json.load(f)
            metadata["coverage"] = coverage_data

    return DocumentResponse(
        doc_id=doc_id,
        content=content,
        metadata=metadata
    )


@router.get("/document/{doc_id}/page/{page_number}/original", response_model=OriginalPageResponse)
async def get_original_page(
    doc_id: str,
    page_number: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Get original PDF/PPT page content by page number (verifies ownership if authenticated)"""
    try:
        # Verify ownership if user is authenticated
        if current_user:
            doc_record = db.query(ComprehensiveLearningDoc).filter(
                ComprehensiveLearningDoc.doc_id == doc_id
            ).first()
            if doc_record and doc_record.user_id and doc_record.user_id != current_user.id:
                return OriginalPageResponse(
                    page_number=page_number,
                    text="",
                    tables=[],
                    success=False,
                    error="You don't have permission to access this document"
                )
        # Extract short upload_id from doc_id
        # Format: "bilingual-comp-{upload_id}" or "english-comp-{upload_id}"
        short_upload_id = doc_id.replace("bilingual-comp-", "").replace("english-comp-", "")

        # Find the full upload_id by searching for files that start with short_upload_id
        pattern = os.path.join(UPLOADS_DIR, f"{short_upload_id}*")
        matching_files = glob.glob(pattern)

        if not matching_files:
            return OriginalPageResponse(
                page_number=page_number,
                text="",
                tables=[],
                success=False,
                error=f"No upload file found for doc_id: {doc_id}"
            )

        # Get the full upload_id from the filename
        filename = os.path.basename(matching_files[0])
        full_upload_id = os.path.splitext(filename)[0]  # Remove extension

        # Extract page content using PDF extractor
        page_data = pdf_extractor.extract_page(
            upload_id=full_upload_id,
            page_number=page_number
        )

        if not page_data.get("success"):
            return OriginalPageResponse(
                page_number=page_number,
                text="",
                tables=[],
                success=False,
                error=page_data.get("error", "Failed to extract page")
            )

        return OriginalPageResponse(
            page_number=page_number,
            text=page_data.get("text", ""),
            tables=page_data.get("tables", []),
            success=True
        )

    except Exception as e:
        return OriginalPageResponse(
            page_number=page_number,
            text="",
            tables=[],
            success=False,
            error=str(e)
        )


def convert_pptx_to_pdf(pptx_path: str) -> str:
    """Convert PPTX to PDF using LibreOffice and return PDF path (with caching)"""
    # Create cache directory for converted PDFs
    cache_dir = "data/pdf_cache"
    os.makedirs(cache_dir, exist_ok=True)

    # Generate cached PDF path based on PPTX filename
    pptx_filename = Path(pptx_path).stem
    cached_pdf_path = os.path.join(cache_dir, f"{pptx_filename}.pdf")

    # Check if cached PDF exists and is newer than PPTX
    if os.path.exists(cached_pdf_path):
        pptx_mtime = os.path.getmtime(pptx_path)
        pdf_mtime = os.path.getmtime(cached_pdf_path)
        if pdf_mtime >= pptx_mtime:
            # Use cached PDF
            return cached_pdf_path

    # Check if LibreOffice is available
    libreoffice_paths = [
        '/Applications/LibreOffice.app/Contents/MacOS/soffice',
        '/usr/bin/soffice',
        '/usr/local/bin/soffice'
    ]

    soffice_path = None
    for path in libreoffice_paths:
        if os.path.exists(path):
            soffice_path = path
            break

    if not soffice_path:
        raise Exception("LibreOffice not found. Please install LibreOffice or convert PPTX to PDF manually.")

    try:
        # Convert to cache directory instead of temp directory
        subprocess.run([
            soffice_path,
            '--headless', '--convert-to', 'pdf',
            '--outdir', cache_dir, pptx_path
        ], check=True, capture_output=True, timeout=30)

        if not os.path.exists(cached_pdf_path):
            raise Exception("PDF conversion failed")
        return cached_pdf_path
    except Exception as e:
        raise Exception(f"Error converting PPTX: {str(e)}")


@router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Delete a generated document and its associated files"""
    # Verify ownership if user is authenticated
    if current_user:
        doc_record = db.query(ComprehensiveLearningDoc).filter(
            ComprehensiveLearningDoc.doc_id == doc_id
        ).first()
        if doc_record and doc_record.user_id and doc_record.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="You don't have permission to delete this document")

    # Delete associated files
    files_to_delete = [
        os.path.join(DATA_DIR, f"{doc_id}.json"),
        os.path.join(DATA_DIR, f"{doc_id}.md"),
        os.path.join(DATA_DIR, f"{doc_id}_coverage.json"),
        os.path.join(DATA_DIR, f"{doc_id}_quality_report.json"),
    ]

    deleted_any = False
    for f in files_to_delete:
        if os.path.exists(f):
            os.remove(f)
            deleted_any = True

    if not deleted_any:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete DB record if exists
    doc_record = db.query(ComprehensiveLearningDoc).filter(
        ComprehensiveLearningDoc.doc_id == doc_id
    ).first()
    if doc_record:
        db.delete(doc_record)
        db.commit()

    return {"message": "Document deleted successfully"}


@router.api_route("/document/{doc_id}/page/{page_number}/image", methods=["GET", "HEAD"])
async def get_page_image(
    doc_id: str,
    page_number: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Render PDF/PPTX page as image (verifies ownership if authenticated)"""
    try:
        # Verify ownership if user is authenticated
        if current_user:
            doc_record = db.query(ComprehensiveLearningDoc).filter(
                ComprehensiveLearningDoc.doc_id == doc_id
            ).first()
            if doc_record and doc_record.user_id and doc_record.user_id != current_user.id:
                raise HTTPException(
                    status_code=403,
                    detail="You don't have permission to access this document"
                )
        # Extract short upload_id from doc_id
        short_upload_id = doc_id.replace("bilingual-comp-", "").replace("english-comp-", "")

        # Find the full upload_id
        pattern = os.path.join(UPLOADS_DIR, f"{short_upload_id}*")
        matching_files = glob.glob(pattern)

        if not matching_files:
            raise HTTPException(status_code=404, detail="File not found")

        # Get the file path
        file_path = matching_files[0]

        # Check if it's a PPTX file and convert to PDF (cached)
        if file_path.endswith(('.pptx', '.ppt')):
            pdf_path = convert_pptx_to_pdf(file_path)
        else:
            pdf_path = file_path

        # Open PDF and render page
        doc = fitz.open(pdf_path)

        # Check if page number is valid (1-indexed)
        if page_number < 1 or page_number > len(doc):
            doc.close()
            raise HTTPException(status_code=400, detail=f"Invalid page number. PDF has {len(doc)} pages.")

        # Get page (0-indexed in PyMuPDF)
        page = doc[page_number - 1]

        # Render page to image at 2x resolution for better quality
        mat = fitz.Matrix(2, 2)  # 2x zoom for better quality
        pix = page.get_pixmap(matrix=mat)

        # Convert to PNG bytes
        img_bytes = pix.tobytes("png")

        doc.close()

        # Return as PNG image with cache headers
        return Response(
            content=img_bytes,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=3600"}
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error rendering page: {str(e)}")
