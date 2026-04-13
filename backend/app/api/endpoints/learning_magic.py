"""
Learning Magic API Endpoints
Handles scaffolded learning material generation
"""
import json
import uuid
import logging
import os
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.db.base import get_db
from app.db.models import UploadedFile, LearningMagicDoc
from app.services.ppt_processor import PPTProcessor
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.learning_magic_generator import LearningMagicGenerator
from app.services.mindmap_generator import MindMapGenerator
from app.services.deepseek_service import DeepSeekService
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response Models
class GenerateLearningMagicRequest(BaseModel):
    upload_id: str
    subject: str
    week_number: int = 1
    student_level: str = "intermediate"  # beginner, intermediate, advanced
    language: str = "en"  # en or bilingual


class LearningMagicResponse(BaseModel):
    doc_id: str
    status: str
    subject: Optional[str] = None
    week_number: Optional[int] = None
    student_level: Optional[str] = None
    language: Optional[str] = None
    generation_time: Optional[int] = None
    total_knowledge_points: Optional[int] = None
    error_message: Optional[str] = None
    phases: Optional[dict] = None
    mindmap: Optional[dict] = None
    metadata: Optional[dict] = None


# Background Task
async def generate_learning_magic_task(
    doc_id: str,
    upload_id: str,
    subject: str,
    week_number: int,
    student_level: str,
    language: str
):
    """Background task to generate Learning Magic document"""

    from app.db.base import SessionLocal
    db = SessionLocal()

    try:
        logger.info(f"Starting Learning Magic generation for doc_id: {doc_id}")

        # Get uploaded file
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.upload_id == upload_id
        ).first()

        if not uploaded_file:
            raise ValueError(f"Upload ID not found: {upload_id}")

        # Process file to extract slides
        logger.info(f"Processing file: {uploaded_file.filename}")

        ocr_service = OCRService()

        if uploaded_file.file_type in ['ppt', 'pptx']:
            processor = PPTProcessor(ocr_service)
            result = processor.process_ppt(uploaded_file.file_path)
            slides = result['slides']
        elif uploaded_file.file_type == 'pdf':
            processor = PDFProcessor(ocr_service)
            result = processor.process_pdf(uploaded_file.file_path)
            slides = result['slides']  # process_pdf() returns 'slides' key (pages normalized as slides)
        else:
            raise ValueError(f"Unsupported file type: {uploaded_file.file_type}")

        logger.info(f"Extracted {len(slides)} slides/pages")

        # Extract knowledge points
        logger.info("Extracting knowledge points...")
        extractor = KnowledgeExtractor()
        knowledge_points = extractor.extract_from_slides(
            slides=slides,
            ppt_metadata={
                "subject": subject,
                "week": week_number,
                "filename": uploaded_file.filename
            }
        )

        logger.info(f"Extracted {len(knowledge_points)} knowledge points")

        # Generate Learning Magic document
        logger.info("Generating 5-phase Learning Magic document...")
        deepseek = DeepSeekService()

        # Initialize RAG (optional)
        rag_service = None
        try:
            vector_service = VectorService(
                persist_directory=f"./vector-db/learning_magic_{upload_id}",
                collection_name=f"lm_{upload_id}"
            )
            rag_service = RAGService(vector_service)
        except Exception as e:
            logger.warning(f"RAG service initialization failed: {e}")

        generator = LearningMagicGenerator(
            deepseek_service=deepseek,
            rag_service=rag_service
        )

        start_time = datetime.now()

        learning_magic_doc = await generator.generate_complete_document(
            knowledge_points=knowledge_points,
            subject=subject,
            week_number=week_number,
            student_level=student_level,
            language=language
        )

        # Generate mind map
        logger.info("Generating mind map...")
        mindmap_gen = MindMapGenerator(deepseek)
        mindmap_data = await mindmap_gen.generate_mindmap(
            knowledge_points=knowledge_points,
            subject=subject
        )

        learning_magic_doc['mindmap'] = mindmap_data

        end_time = datetime.now()
        generation_time = int((end_time - start_time).total_seconds())

        # Save to files
        output_dir = Path("./data/learning_magic")
        output_dir.mkdir(parents=True, exist_ok=True)

        json_path = output_dir / f"{doc_id}.json"
        md_path = output_dir / f"{doc_id}.md"

        # Save JSON
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(learning_magic_doc, f, indent=2, ensure_ascii=False)

        # Save Markdown
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"# Learning Magic: {subject} - Week {week_number}\n\n")
            f.write(f"**Student Level:** {student_level}\n")
            f.write(f"**Generated:** {learning_magic_doc['generated_at']}\n")
            f.write(f"**Generation Time:** {generation_time} seconds\n\n")
            f.write("---\n\n")

            for phase_key, phase_data in learning_magic_doc['phases'].items():
                f.write(f"## {phase_data['title']}\n\n")
                f.write(f"*{phase_data['description']}*\n\n")
                f.write(f"{phase_data['content']}\n\n")
                f.write("---\n\n")

        logger.info(f"Saved Learning Magic to {json_path}")

        # Update database
        doc = db.query(LearningMagicDoc).filter(
            LearningMagicDoc.doc_id == doc_id
        ).first()

        doc.status = "completed"
        doc.json_path = str(json_path)
        doc.md_path = str(md_path)
        doc.total_knowledge_points = learning_magic_doc['metadata']['total_knowledge_points']
        doc.generation_time = generation_time

        db.commit()

        logger.info(f"Learning Magic generation completed: {doc_id}")

    except Exception as e:
        logger.error(f"Learning Magic generation failed: {str(e)}", exc_info=True)

        # Update database with error
        doc = db.query(LearningMagicDoc).filter(
            LearningMagicDoc.doc_id == doc_id
        ).first()

        if doc:
            doc.status = "failed"
            doc.error_message = str(e)
            db.commit()

        raise

    finally:
        db.close()


# API Endpoints
@router.post("/generate", response_model=LearningMagicResponse)
async def generate_learning_magic(
    request: GenerateLearningMagicRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start Learning Magic generation as background task

    Generates 5-phase scaffolded learning materials:
    - Phase 1: Foundation & Curiosity (The "Why")
    - Phase 2: Conceptual Scaffolding (The "What")
    - Phase 3: Methodology (The "How")
    - Phase 4: Guided Practice (The "Do")
    - Phase 5: Metacognition (The "Reflect")
    """

    # Verify upload exists
    uploaded_file = db.query(UploadedFile).filter(
        UploadedFile.upload_id == request.upload_id
    ).first()

    if not uploaded_file:
        raise HTTPException(status_code=404, detail="Upload ID not found")

    # Create Learning Magic doc record
    doc_id = f"lm-{uuid.uuid4()}"

    doc = LearningMagicDoc(
        doc_id=doc_id,
        upload_id=request.upload_id,
        subject=request.subject,
        week_number=request.week_number,
        student_level=request.student_level,
        language=request.language,
        status="generating"
    )

    db.add(doc)
    db.commit()

    # Start background generation
    background_tasks.add_task(
        generate_learning_magic_task,
        doc_id=doc_id,
        upload_id=request.upload_id,
        subject=request.subject,
        week_number=request.week_number,
        student_level=request.student_level,
        language=request.language
    )

    logger.info(f"Learning Magic generation started: {doc_id}")

    return LearningMagicResponse(
        doc_id=doc_id,
        upload_id=request.upload_id,
        status="generating",
        subject=request.subject,
        week_number=request.week_number,
        student_level=request.student_level,
        language=request.language
    )


@router.get("/{doc_id}", response_model=LearningMagicResponse)
async def get_learning_magic(doc_id: str, db: Session = Depends(get_db)):
    """
    Get Learning Magic generation status and result

    Returns full document if completed, or status if still generating
    """

    doc = db.query(LearningMagicDoc).filter(
        LearningMagicDoc.doc_id == doc_id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Learning Magic document not found")

    # If completed, load full document
    if doc.status == "completed" and doc.json_path and os.path.exists(doc.json_path):
        with open(doc.json_path, 'r', encoding='utf-8') as f:
            full_doc = json.load(f)

        return LearningMagicResponse(
            doc_id=doc_id,
            upload_id=doc.upload_id,
            status="completed",
            subject=doc.subject,
            week_number=doc.week_number,
            student_level=doc.student_level,
            language=doc.language,
            generation_time=doc.generation_time,
            total_knowledge_points=doc.total_knowledge_points,
            phases=full_doc.get('phases'),
            mindmap=full_doc.get('mindmap'),
            metadata=full_doc.get('metadata')
        )

    # Otherwise return status
    return LearningMagicResponse(
        doc_id=doc_id,
        upload_id=doc.upload_id,
        status=doc.status,
        subject=doc.subject,
        week_number=doc.week_number,
        student_level=doc.student_level,
        language=doc.language,
        error_message=doc.error_message
    )
