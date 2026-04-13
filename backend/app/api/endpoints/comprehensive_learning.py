"""
Comprehensive Learning API endpoints - Generate 100% coverage learning documents
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pathlib import Path
import uuid
import json
from datetime import datetime
from typing import Optional

from app.db.base import get_db
from app.db.models import UploadedFile, ComprehensiveLearningDoc, User
from app.auth.dependencies import get_current_user_optional
from app.models.requests import GenerateComprehensiveRequest
from app.models.responses import ComprehensiveLearningResponse
from app.services.ppt_processor import PPTProcessor
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.content_mapper import ContentMapper
from app.services.comprehensive_generator import ComprehensiveGenerator
from app.services.comprehensive_generator_async import AsyncComprehensiveGenerator
from app.services.bilingual_generator import BilingualGenerator
from app.services.bilingual_generator_async import AsyncBilingualGenerator
from app.services.tranche_orchestrator import TrancheOrchestrator
from app.services.coverage_verifier import CoverageVerifier
from app.services.image_descriptor import ImageDescriptor
from app.services.deepseek_service import DeepSeekService
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["comprehensive-learning"])

# Directory for generated documents
COMPREHENSIVE_DIR = Path("./data/comprehensive_learning")
COMPREHENSIVE_DIR.mkdir(parents=True, exist_ok=True)


def generate_comprehensive_learning_task(
    doc_id: str,
    upload_id: str,
    student_level: str,
    language: str,
    week_number: int,
    subject: Optional[str]
):
    """
    Background task to generate Comprehensive Learning document
    """
    from app.db.base import SessionLocal
    db = SessionLocal()

    start_time = datetime.utcnow()

    try:
        # Get document record
        doc_record = db.query(ComprehensiveLearningDoc).filter(
            ComprehensiveLearningDoc.doc_id == doc_id
        ).first()

        if not doc_record:
            logger.error(f"Comprehensive doc record not found: {doc_id}")
            return

        # Get upload record
        upload_record = db.query(UploadedFile).filter(
            UploadedFile.upload_id == upload_id
        ).first()

        if not upload_record or upload_record.status != "completed":
            raise Exception(f"Upload not found or not completed: {upload_id}")

        logger.info(f"Generating Comprehensive Learning for {upload_record.filename}")

        # Update progress: Starting
        doc_record.started_at = start_time
        doc_record.current_step = "Initializing services..."
        doc_record.progress_percentage = 5
        db.commit()

        # Initialize services
        ocr_service = OCRService()
        deepseek_service = DeepSeekService()
        vector_service = VectorService(collection_name=upload_id)
        rag_service = RAGService(vector_service=vector_service)

        image_descriptor = ImageDescriptor(llm_service=deepseek_service)
        content_mapper = ContentMapper()
        coverage_verifier = CoverageVerifier()

        # Check language and initialize appropriate generators
        is_bilingual = language in ['zh', 'zh-bilingual', 'Chinese', 'bilingual']

        if is_bilingual:
            # Initialize SYNC bilingual generator (fallback)
            comprehensive_generator = BilingualGenerator(
                llm_service=deepseek_service,
                image_descriptor=image_descriptor,
                rag_service=rag_service
            )

            # Initialize ASYNC bilingual generator for parallel processing (10× faster!)
            async_generator = AsyncBilingualGenerator(
                llm_service=deepseek_service,
                image_descriptor=image_descriptor,
                rag_service=rag_service,
                max_concurrent=10  # Process 10 pages in parallel
            )

            logger.info("Using ASYNC BILINGUAL parallel processing mode (10× faster)")
        else:
            # Initialize SYNC English generator (fallback)
            comprehensive_generator = ComprehensiveGenerator(
                llm_service=deepseek_service,
                image_descriptor=image_descriptor,
                rag_service=rag_service
            )

            # Initialize ASYNC English generator for parallel processing (10× faster!)
            async_generator = AsyncComprehensiveGenerator(
                llm_service=deepseek_service,
                image_descriptor=image_descriptor,
                rag_service=rag_service,
                max_concurrent=10  # Process 10 pages in parallel
            )

            logger.info("Using ASYNC ENGLISH parallel processing mode (10× faster)")

        # Initialize Tranche Orchestrator with ASYNC support
        tranche_orchestrator = TrancheOrchestrator(
            comprehensive_generator=comprehensive_generator,  # Fallback
            content_mapper=content_mapper,
            tranche_size=30,  # Process in 30-page tranches
            async_generator=async_generator,  # Enable async mode
            max_concurrent=10  # Batch size for parallel processing
        )

        # Detect file type and use appropriate processor
        file_extension = Path(upload_record.file_path).suffix.lower()

        if file_extension == '.pdf':
            logger.info(f"Processing PDF comprehensively: {upload_record.filename}")
            processor = PDFProcessor(ocr_service=ocr_service)
            processed_data = processor.process_pdf_comprehensive(upload_record.file_path)
        else:
            logger.info(f"Processing PPT comprehensively: {upload_record.filename}")
            processor = PPTProcessor(ocr_service=ocr_service)
            processed_data = processor.process_ppt_comprehensive(upload_record.file_path)

        total_pages = len(processed_data['pages'])
        logger.info(f"Extracted {total_pages} pages with comprehensive content")

        # Update progress: Processing complete
        doc_record.current_step = f"Processing complete - {total_pages} pages extracted"
        doc_record.progress_percentage = 15
        doc_record.total_pages = total_pages  # Set total pages here!
        db.commit()

        # Create content map
        logger.info("Creating content map for 100% coverage tracking...")
        content_map = content_mapper.map_content(processed_data)

        # Generate comprehensive document using TRANCHE-BASED approach
        logger.info("Generating comprehensive learning document with TRANCHE-BASED processing...")
        logger.info(f"Processing {total_pages} pages in 30-page tranches")

        # Progress callback to update database during tranche processing
        def progress_callback(tranche_idx, total_tranches, status):
            """Update database with tranche progress"""
            if status == "completed":
                # Update total_pages in database after each tranche
                current_pages = (tranche_idx + 1) * 30 if tranche_idx < total_tranches - 1 else total_pages
                doc_record.total_pages = current_pages
                doc_record.pages_processed = current_pages

                # Calculate progress percentage (20% for setup, 70% for generation, 10% for verification)
                generation_progress = int(20 + (70 * (tranche_idx + 1) / total_tranches))
                doc_record.progress_percentage = generation_progress

                # Update current step
                doc_record.current_step = f"Generating content - Tranche {tranche_idx + 1}/{total_tranches} ({current_pages}/{total_pages} pages)"

                # Estimate time remaining
                elapsed_time = (datetime.utcnow() - start_time).total_seconds()
                if tranche_idx > 0:
                    time_per_tranche = elapsed_time / (tranche_idx + 1)
                    remaining_tranches = total_tranches - (tranche_idx + 1)
                    doc_record.estimated_time_remaining = int(time_per_tranche * remaining_tranches)

                db.commit()
                logger.info(f"Tranche {tranche_idx + 1}/{total_tranches} completed - {current_pages} pages processed")

        comprehensive_doc = tranche_orchestrator.generate_tranched_document(
            content_map=content_map,
            processed_data=processed_data,
            subject=subject or upload_record.filename,
            week_number=week_number,
            student_level=student_level,
            language=language,
            progress_callback=progress_callback
        )

        # Verify 100% coverage
        logger.info("Verifying content coverage...")
        doc_record.current_step = "Verifying content coverage..."
        doc_record.progress_percentage = 90
        db.commit()

        coverage_report = coverage_verifier.verify_coverage(
            content_map=content_map,
            generated_document=comprehensive_doc
        )

        coverage_percentage = coverage_report['overall_coverage']
        logger.info(f"Coverage: {coverage_percentage:.1f}%")

        if not coverage_report['passed']:
            logger.warning(f"Coverage below 100%: {coverage_percentage:.1f}%")
            logger.warning(f"Missing {len(coverage_report['missing_content'])} items")

        # Update progress: Saving files
        doc_record.current_step = "Saving generated content..."
        doc_record.progress_percentage = 95
        db.commit()

        # Save to files
        json_filename = f"{doc_id}.json"
        md_filename = f"{doc_id}.md"
        coverage_filename = f"{doc_id}_coverage.json"

        json_path = COMPREHENSIVE_DIR / json_filename
        md_path = COMPREHENSIVE_DIR / md_filename
        coverage_path = COMPREHENSIVE_DIR / coverage_filename

        # Save JSON
        with json_path.open('w', encoding='utf-8') as f:
            json.dump(comprehensive_doc, f, indent=2, ensure_ascii=False)

        # Save coverage report
        with coverage_path.open('w', encoding='utf-8') as f:
            json.dump(coverage_report, f, indent=2, ensure_ascii=False)

        # Save Markdown
        md_content = format_to_markdown(comprehensive_doc)
        with md_path.open('w', encoding='utf-8') as f:
            f.write(md_content)

        # Calculate generation time
        end_time = datetime.utcnow()
        generation_seconds = int((end_time - start_time).total_seconds())

        # Update database record
        doc_record.status = "completed"
        doc_record.json_path = str(json_path)
        doc_record.md_path = str(md_path)
        doc_record.total_pages = total_pages
        doc_record.coverage_percentage = int(coverage_percentage)
        doc_record.generation_time = generation_seconds
        doc_record.progress_percentage = 100
        doc_record.current_step = "Completed!"
        doc_record.estimated_time_remaining = 0

        db.commit()

        logger.info(f"✅ Comprehensive Learning generated successfully")
        logger.info(f"  - Total Pages: {total_pages}")
        logger.info(f"  - Coverage: {coverage_percentage:.1f}%")
        logger.info(f"  - Generation Time: {generation_seconds}s")
        logger.info(f"  - JSON: {json_path}")
        logger.info(f"  - Markdown: {md_path}")

    except Exception as e:
        logger.error(f"Error generating Comprehensive Learning: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

        # Update database with error
        if doc_record:
            doc_record.status = "failed"
            doc_record.error_message = str(e)
            db.commit()

    finally:
        db.close()


def format_to_markdown(comprehensive_doc: dict) -> str:
    """
    Convert Comprehensive Learning document to Markdown format

    Args:
        comprehensive_doc: Complete document dict with metadata and pages

    Returns:
        Markdown formatted string
    """
    md_lines = []

    # Add header
    metadata = comprehensive_doc.get('metadata', {})
    md_lines.append(f"# {metadata.get('subject', 'Comprehensive Learning Document')}")
    md_lines.append(f"Week: {metadata.get('week_number', 'N/A')}")
    md_lines.append(f"Student Level: {metadata.get('student_level', 'N/A')}")
    md_lines.append(f"Language: {metadata.get('language', 'en')}")
    md_lines.append(f"Generation Type: {metadata.get('generation_type', 'comprehensive')}")
    md_lines.append("")

    # Add prerequisites
    prerequisites = comprehensive_doc.get('prerequisites', '')
    if prerequisites:
        md_lines.append(prerequisites)
        md_lines.append("")

    # Add each page (MUST use "## Page N: title" format for frontend regex matching)
    pages = comprehensive_doc.get('pages', [])
    for page in pages:
        page_num = page.get('page_number', 0)
        title = page.get('title', f'Page {page_num}')
        content = page.get('content', '')

        md_lines.append(f"## Page {page_num}: {title}")
        md_lines.append("")
        md_lines.append(content)
        md_lines.append("")

        # Add images if any
        images = page.get('images', [])
        if images:
            md_lines.append("### Visual Elements")
            md_lines.append("")
            for idx, img in enumerate(images, 1):
                md_lines.append(f"**Image {idx}**: {img.get('type', 'Image')}")
                md_lines.append(f"{img.get('description', '')}")
                md_lines.append("")

        md_lines.append("---")
        md_lines.append("")

    # Add summary
    summary = comprehensive_doc.get('summary', '')
    if summary:
        md_lines.append("## Summary")
        md_lines.append("")
        md_lines.append(summary)
        md_lines.append("")

    return "\n".join(md_lines)


@router.post("/generate", response_model=ComprehensiveLearningResponse)
async def generate_comprehensive_learning(
    background_tasks: BackgroundTasks,
    request: GenerateComprehensiveRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """
    Generate a comprehensive learning document with 100% content coverage

    This endpoint creates a page-by-page comprehensive explanation that:
    - Explains EVERY word, concept, and term
    - Assumes ZERO prior knowledge
    - Describes ALL images in detail
    - Derives ALL formulas step-by-step
    - Focuses on exam preparation

    Returns doc_id for tracking generation progress
    """
    # Verify upload exists and is completed
    upload_record = db.query(UploadedFile).filter(
        UploadedFile.upload_id == request.upload_id
    ).first()

    if not upload_record:
        raise HTTPException(
            status_code=404,
            detail=f"Upload ID not found: {request.upload_id}"
        )

    # If user is authenticated, verify they own this upload
    if current_user and upload_record.user_id and upload_record.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to access this upload"
        )

    if upload_record.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Upload is not ready. Current status: {upload_record.status}"
        )

    # Generate unique document ID with 'comp-' prefix
    doc_id = f"comp-{uuid.uuid4()}"

    # Create database record with user_id if authenticated
    doc_record = ComprehensiveLearningDoc(
        doc_id=doc_id,
        upload_id=request.upload_id,
        user_id=current_user.id if current_user else None,
        subject=request.subject or upload_record.filename,
        week_number=request.week_number or 1,
        student_level=request.student_level,
        language=request.language,
        status="generating",
        generated_at=datetime.utcnow()
    )

    try:
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)

        logger.info(f"Comprehensive Learning doc record created: {doc_id}")

    except Exception as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create document record")

    # Add background generation task
    background_tasks.add_task(
        generate_comprehensive_learning_task,
        doc_id=doc_id,
        upload_id=request.upload_id,
        student_level=request.student_level,
        language=request.language,
        week_number=request.week_number or 1,
        subject=request.subject
    )

    logger.info(f"Background comprehensive generation started for {doc_id}")

    return ComprehensiveLearningResponse(
        doc_id=doc_id,
        upload_id=request.upload_id,
        status="generating",
        subject=doc_record.subject,
        week_number=doc_record.week_number,
        student_level=doc_record.student_level,
        language=doc_record.language,
        document=None,
        coverage_report=None,
        total_pages=None,
        coverage_percentage=None,
        generation_time=None,
        error_message=None,
        progress_percentage=0,
        current_step="Starting generation...",
        pages_processed=0,
        estimated_time_remaining=None,
        started_at=datetime.utcnow()
    )


@router.get("/", response_model=dict)
async def list_comprehensive_learning_documents(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """
    List all comprehensive learning documents

    Returns a list of all generated documents with basic metadata.
    If authenticated, returns only user's documents.
    If anonymous, returns all documents.
    """
    query = db.query(ComprehensiveLearningDoc)

    # Filter by user_id if authenticated
    if current_user:
        query = query.filter(ComprehensiveLearningDoc.user_id == current_user.id)

    docs = query.order_by(
        ComprehensiveLearningDoc.generated_at.desc()
    ).all()

    documents = []
    for doc in docs:
        documents.append({
            "doc_id": doc.doc_id,
            "upload_id": doc.upload_id,
            "filename": doc.subject,  # Using subject as filename for display
            "subject": doc.subject,
            "week_number": doc.week_number,
            "status": doc.status,
            "total_pages": doc.total_pages or 0,
            "coverage_percentage": doc.coverage_percentage or 0,
            "created_at": doc.generated_at.isoformat() if doc.generated_at else None,
            "language": doc.language
        })

    return {"documents": documents}


@router.get("/{doc_id}", response_model=ComprehensiveLearningResponse)
async def get_comprehensive_learning(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """
    Get Comprehensive Learning document by doc_id

    Returns the complete generated document with all pages and coverage report.
    If authenticated, verifies user owns the document.
    """
    doc_record = db.query(ComprehensiveLearningDoc).filter(
        ComprehensiveLearningDoc.doc_id == doc_id
    ).first()

    # Fallback: If not found and doc_id looks like a shortened ID, try to find full UUID
    if not doc_record and len(doc_id.split('-')) <= 3:  # Shortened ID has fewer dashes
        # Try to find a document that starts with this shortened ID
        doc_record = db.query(ComprehensiveLearningDoc).filter(
            ComprehensiveLearningDoc.doc_id.like(f"{doc_id}-%")
        ).first()

        if doc_record:
            logger.info(f"Found document with full UUID: {doc_record.doc_id} for shortened ID: {doc_id}")

    if not doc_record:
        raise HTTPException(
            status_code=404,
            detail=f"Document ID not found: {doc_id}"
        )

    # If user is authenticated and document has a user_id, verify ownership
    if current_user and doc_record.user_id and doc_record.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to access this document"
        )

    # Load document and coverage from JSON files if completed
    document = None
    coverage_report = None
    content = None

    if doc_record.status == "completed" and doc_record.json_path:
        try:
            # Load main document
            with open(doc_record.json_path, 'r', encoding='utf-8') as f:
                document = json.load(f)

            # Load markdown content
            md_path = Path(doc_record.json_path).with_suffix('.md')
            if md_path.exists():
                with open(md_path, 'r', encoding='utf-8') as f:
                    content = f.read()

            # Fallback: if md file missing or content has no page headers,
            # regenerate from JSON to ensure "## Page N:" format exists
            if document and (not content or '## Page ' not in content):
                logger.warning(f"Markdown missing or malformed for {doc_id}, regenerating from JSON")
                content = format_to_markdown(document)
                # Save the regenerated md file for future requests
                try:
                    md_path = Path(doc_record.json_path).with_suffix('.md')
                    with open(md_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    logger.info(f"Saved regenerated markdown to {md_path}")
                except Exception as save_err:
                    logger.warning(f"Could not save regenerated md: {save_err}")

            # Load coverage report
            coverage_path = Path(doc_record.json_path).parent / f"{doc_record.doc_id}_coverage.json"
            if coverage_path.exists():
                with open(coverage_path, 'r', encoding='utf-8') as f:
                    coverage_report = json.load(f)

        except Exception as e:
            logger.error(f"Error loading JSON: {str(e)}")

    return ComprehensiveLearningResponse(
        doc_id=doc_record.doc_id,
        upload_id=doc_record.upload_id,
        status=doc_record.status,
        subject=doc_record.subject,
        week_number=doc_record.week_number,
        student_level=doc_record.student_level,
        language=doc_record.language,
        content=content,
        document=document,
        coverage_report=coverage_report,
        total_pages=doc_record.total_pages,
        coverage_percentage=float(doc_record.coverage_percentage) if doc_record.coverage_percentage else None,
        generation_time=doc_record.generation_time,
        error_message=doc_record.error_message,
        progress_percentage=doc_record.progress_percentage or 0,
        current_step=doc_record.current_step,
        pages_processed=doc_record.pages_processed or 0,
        estimated_time_remaining=doc_record.estimated_time_remaining,
        started_at=doc_record.started_at
    )
