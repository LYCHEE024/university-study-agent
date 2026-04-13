#!/usr/bin/env python
"""
Generate English-only comprehensive learning document
Uses TrancheOrchestrator + AsyncComprehensiveGenerator for parallel processing (10× faster)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.ppt_processor import PPTProcessor
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.content_mapper import ContentMapper
from app.services.comprehensive_generator import ComprehensiveGenerator
from app.services.comprehensive_generator_async import AsyncComprehensiveGenerator
from app.services.tranche_orchestrator import TrancheOrchestrator
from app.services.coverage_verifier import CoverageVerifier
from app.services.image_descriptor import ImageDescriptor
from app.services.deepseek_service import DeepSeekService
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.config.subject_config import SubjectDetector, get_subject_config
from pathlib import Path
import json
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_subject_from_pdf(processed_data: dict, filename: str) -> str:
    """
    Extract subject from PDF first page content

    Args:
        processed_data: Processed PDF data with pages and content_blocks
        filename: Fallback filename if extraction fails

    Returns:
        Extracted subject string
    """
    try:
        # Get first page content blocks
        first_page = processed_data['pages'][0]
        content_blocks = first_page.get('content_blocks', [])

        # Extract first 3 text blocks (usually contains course code, title, subtitle)
        text_blocks = []
        for block in content_blocks[:6]:  # Check first 6 blocks
            if block['type'] == 'paragraph':
                text = block['text'].strip()
                # Skip page numbers and very short text
                if len(text) > 3 and not text.endswith('/'):
                    text_blocks.append(text)
                if len(text_blocks) >= 3:
                    break

        if text_blocks:
            # Combine first 2-3 blocks as subject
            # Example: "25557 Applied Corporate Finance" + "Lecture 2: Valuing Projects and Firms"
            subject = " - ".join(text_blocks[:min(2, len(text_blocks))])
            logger.info(f"📋 Extracted subject from PDF: {subject}")
            return subject
        else:
            logger.warning("⚠️  Could not extract subject from PDF, using filename")
            return filename.replace('.pdf', '').replace('.ppt', '').replace('.pptx', '')

    except Exception as e:
        logger.error(f"Error extracting subject: {e}")
        return filename.replace('.pdf', '').replace('.ppt', '').replace('.pptx', '')


def generate_english_comprehensive(upload_id: str, subject: str = None, week_number: int = 1, max_pages: int = None):
    """
    Generate English-only comprehensive learning document

    Args:
        upload_id: Upload ID of the PDF/PPT
        subject: Optional subject override. If None, will auto-extract from PDF
        week_number: Week number for the course
        max_pages: Optional maximum number of pages to generate (for partial generation)
    """

    print("="*80)
    print("ENGLISH COMPREHENSIVE LEARNING GENERATION")
    print("="*80)
    print(f"Upload ID: {upload_id}")
    if subject:
        print(f"Subject (manual): {subject}")
    print(f"Week: {week_number}")
    print(f"Format: English only")
    print(f"Method: Tranche-based with async parallel processing (10× faster)")
    print("="*80)
    print()

    start_time = datetime.now()

    # Get upload file path from database
    from app.db.base import SessionLocal
    from app.db.models import UploadedFile

    db = SessionLocal()
    upload_record = db.query(UploadedFile).filter(
        UploadedFile.upload_id == upload_id
    ).first()

    if not upload_record or upload_record.status != "completed":
        print(f"❌ Upload not found or not completed: {upload_id}")
        db.close()
        return

    file_path = upload_record.file_path
    filename = upload_record.filename
    print(f"📁 Processing file: {filename}")
    print(f"📂 Path: {file_path}")
    print()

    try:
        # Detect file type and use appropriate processor FIRST (to get pages for subject detection)
        file_extension = Path(file_path).suffix.lower()

        # Initialize OCR service for processing
        ocr_service = OCRService()

        if file_extension == '.pdf':
            print(f"📄 Processing PDF comprehensively...")
            processor = PDFProcessor(ocr_service=ocr_service)
            processed_data = processor.process_pdf_comprehensive(file_path)
        else:
            print(f"📊 Processing PPT comprehensively...")
            processor = PPTProcessor(ocr_service=ocr_service)
            processed_data = processor.process_ppt_comprehensive(file_path)

        total_pages = len(processed_data['pages'])
        print(f"✅ Extracted {total_pages} pages with comprehensive content")

        # Limit pages if max_pages is specified (partial generation)
        if max_pages and max_pages < total_pages:
            print(f"📋 Partial generation: limiting to first {max_pages} of {total_pages} pages")
            processed_data['pages'] = processed_data['pages'][:max_pages]
            total_pages = max_pages
            print(f"✅ Processing {total_pages} pages")

        print()

        # Auto-detect subject type (Finance, Physics, Chemistry, etc.) - BEFORE initializing generators
        print("🔍 Detecting subject type...")
        subject_detector = SubjectDetector()
        detected_subject_type = subject_detector.detect_from_pages(processed_data['pages'])
        subject_config = get_subject_config(detected_subject_type)
        print(f"✅ Detected subject: {detected_subject_type.value}")
        print(f"   - Using {detected_subject_type.value}-specific configuration")
        print(f"   - Number threshold: {subject_config.significant_number_threshold}")
        print(f"   - Number indicators: {', '.join(subject_config.number_indicators[:5])}...")
        print()

        # Auto-extract subject from PDF if not provided
        if not subject:
            subject = extract_subject_from_pdf(processed_data, filename)
            print(f"📋 Auto-extracted subject: {subject}")
        print()

        # Initialize services with subject_config
        print("🔧 Initializing services with subject-specific configuration...")
        deepseek_service = DeepSeekService()
        vector_service = VectorService(collection_name=upload_id)
        rag_service = RAGService(vector_service=vector_service)
        image_descriptor = ImageDescriptor(llm_service=deepseek_service)
        content_mapper = ContentMapper()
        coverage_verifier = CoverageVerifier()

        # Initialize SYNC comprehensive generator (fallback)
        comprehensive_generator = ComprehensiveGenerator(
            llm_service=deepseek_service,
            image_descriptor=image_descriptor,
            rag_service=rag_service,
            subject_config=subject_config  # Pass subject config
        )

        # Initialize ASYNC comprehensive generator for parallel processing (10× faster!)
        async_comprehensive_generator = AsyncComprehensiveGenerator(
            llm_service=deepseek_service,
            image_descriptor=image_descriptor,
            rag_service=rag_service,
            max_concurrent=10,  # Process 10 pages in parallel
            subject_config=subject_config  # Pass subject config
        )

        print("✅ Using ASYNC parallel processing mode (10× faster)")
        print()

        # Initialize Tranche Orchestrator with ASYNC support
        tranche_orchestrator = TrancheOrchestrator(
            comprehensive_generator=comprehensive_generator,  # Fallback
            content_mapper=content_mapper,
            tranche_size=30,  # Process in 30-page tranches
            async_generator=async_comprehensive_generator,  # Enable async mode
            max_concurrent=10  # Batch size for parallel processing
        )

        # Create content map
        print("🗺️  Creating content map for 100% coverage tracking...")
        content_map = content_mapper.map_content(processed_data)
        print(f"✅ Content map created")
        print()

        # Generate comprehensive document using TRANCHE-BASED approach
        print("🇺🇸 Generating ENGLISH comprehensive learning document with TRANCHE-BASED processing...")
        print(f"   - Processing {total_pages} pages in 30-page tranches")
        print(f"   - Language: English only")
        print(f"   - This will be MUCH faster with parallel processing!")
        print()

        # Progress callback to show tranche progress
        def progress_callback(tranche_idx, total_tranches, status):
            """Show tranche progress"""
            if status == "completed":
                current_pages = (tranche_idx + 1) * 30 if tranche_idx < total_tranches - 1 else total_pages
                print(f"✅ Tranche {tranche_idx + 1}/{total_tranches} completed - {current_pages} pages processed")

        comprehensive_doc = tranche_orchestrator.generate_tranched_document(
            content_map=content_map,
            processed_data=processed_data,
            subject=subject,
            week_number=week_number,
            student_level="intermediate",
            language="en",  # English only
            progress_callback=progress_callback
        )

        print()

        # Verify 100% coverage
        print("🔍 Verifying content coverage...")
        coverage_report = coverage_verifier.verify_coverage(
            content_map=content_map,
            generated_document=comprehensive_doc
        )

        coverage_percentage = coverage_report['overall_coverage']
        print(f"✅ Coverage: {coverage_percentage:.1f}%")
        print()

        if not coverage_report['passed']:
            print(f"⚠️  Coverage below 100%: {coverage_percentage:.1f}%")
            print(f"⚠️  Missing {len(coverage_report['missing_content'])} items")
            print()

        # Save to files
        output_dir = Path("./data/comprehensive_learning")
        output_dir.mkdir(parents=True, exist_ok=True)

        doc_id = f"english-comp-{upload_id[:8]}"
        json_filename = f"{doc_id}.json"
        md_filename = f"{doc_id}.md"
        coverage_filename = f"{doc_id}_coverage.json"
        quality_filename = f"{doc_id}_quality_report.json"

        json_path = output_dir / json_filename
        md_path = output_dir / md_filename
        coverage_path = output_dir / coverage_filename
        quality_path = output_dir / quality_filename

        # Add filename to comprehensive_doc metadata
        if 'metadata' not in comprehensive_doc:
            comprehensive_doc['metadata'] = {}
        comprehensive_doc['metadata']['filename'] = filename
        comprehensive_doc['filename'] = filename  # Also add at root level for easy access

        # Save JSON
        print(f"💾 Saving JSON: {json_path}")
        with json_path.open('w', encoding='utf-8') as f:
            json.dump(comprehensive_doc, f, indent=2, ensure_ascii=False)

        # Save coverage report
        print(f"💾 Saving coverage report: {coverage_path}")
        with coverage_path.open('w', encoding='utf-8') as f:
            json.dump(coverage_report, f, indent=2, ensure_ascii=False)

        # Save quality report
        quality_report = comprehensive_doc.get('quality_report', {})
        if quality_report:
            print(f"💾 Saving quality report: {quality_path}")
            with quality_path.open('w', encoding='utf-8') as f:
                json.dump(quality_report, f, indent=2, ensure_ascii=False)

        # Save Markdown
        print(f"💾 Saving Markdown: {md_path}")
        md_content = format_to_markdown(comprehensive_doc)
        with md_path.open('w', encoding='utf-8') as f:
            f.write(md_content)

        # Sync output files to OSS if enabled
        try:
            from app.services.oss_service import oss_service
            if oss_service.enabled:
                prefix = f"comprehensive_learning/{doc_id}"
                oss_service.sync_local_to_oss(str(json_path), f"{prefix}.json")
                oss_service.sync_local_to_oss(str(md_path), f"{prefix}.md")
                oss_service.sync_local_to_oss(str(coverage_path), f"{prefix}_coverage.json")
                if quality_report:
                    oss_service.sync_local_to_oss(str(quality_path), f"{prefix}_quality_report.json")
                print(f"☁️  Synced output files to OSS: {prefix}.*")
        except Exception as oss_err:
            logger.warning(f"OSS sync failed (non-fatal): {oss_err}")

        # Calculate generation time
        end_time = datetime.now()
        generation_seconds = int((end_time - start_time).total_seconds())

        print()
        print("="*80)
        print("✅ ENGLISH COMPREHENSIVE LEARNING GENERATED SUCCESSFULLY!")
        print("="*80)
        print(f"📊 Statistics:")
        print(f"   - Total Pages: {total_pages}")
        print(f"   - Coverage: {coverage_percentage:.1f}%")
        print(f"   - Generation Time: {generation_seconds}s ({generation_seconds/60:.1f} min)")
        print(f"   - Generation Method: Tranche-based with async parallel processing")
        print(f"   - Word Count: ~{sum(p.get('word_count', 0) for p in comprehensive_doc['pages'])}")
        if quality_report:
            print(f"   - Quality Score: {quality_report.get('overall_score', 0):.3f} ({quality_report.get('overall_status', 'UNKNOWN')})")
        print()
        print(f"📁 Output Files:")
        print(f"   - JSON: {json_path}")
        print(f"   - Markdown: {md_path}")
        print(f"   - Coverage: {coverage_path}")
        if quality_report:
            print(f"   - Quality Report: {quality_path}")
        print("="*80)

    except Exception as e:
        logger.error(f"Error generating English comprehensive learning: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        print(f"\n❌ Error: {str(e)}")

    finally:
        db.close()


def format_to_markdown(comprehensive_doc: dict) -> str:
    """
    Convert to Markdown
    """
    md_lines = []

    # Header
    metadata = comprehensive_doc.get('metadata', {})
    md_lines.append(f"# {metadata.get('subject', 'Comprehensive Learning Document')}")
    md_lines.append(f"**Week**: {metadata.get('week_number', 'N/A')}  ")
    md_lines.append(f"**Student Level**: {metadata.get('student_level', 'N/A')}  ")
    md_lines.append(f"**Language**: {metadata.get('language', 'en')}  ")
    md_lines.append(f"**Generation Type**: {metadata.get('generation_type', 'comprehensive')}  ")

    # Show tranche metadata if available
    if metadata.get('total_tranches'):
        md_lines.append(f"**Tranches**: {metadata.get('total_tranches')} × {metadata.get('tranche_size')} pages  ")
        md_lines.append(f"**Parallel Processing**: {metadata.get('max_concurrent')} pages at once  ")

    md_lines.append("")

    # Prerequisites
    prerequisites = comprehensive_doc.get('prerequisites', '')
    if prerequisites:
        md_lines.append("## Prerequisites & Foundation")
        md_lines.append("")
        md_lines.append(prerequisites)
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    # Pages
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

    # Summary
    summary = comprehensive_doc.get('summary', '')
    if summary:
        md_lines.append("## Comprehensive Summary")
        md_lines.append("")
        md_lines.append(summary)
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    # Exam checklist
    exam_checklist = comprehensive_doc.get('exam_checklist', [])
    if exam_checklist:
        md_lines.append("## Exam Preparation Checklist")
        md_lines.append("")

        # Group by category
        categories = {}
        for item in exam_checklist:
            cat = item.get('category', 'general')
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)

        for category, items in categories.items():
            md_lines.append(f"### {category.replace('_', ' ').title()}")
            md_lines.append("")
            for item in items:
                md_lines.append(f"- [ ] {item.get('item', '')}")
            md_lines.append("")

    return "\n".join(md_lines)


if __name__ == "__main__":
    # Configuration
    UPLOAD_ID = "ad612f2d-d206-4f62-9d23-4ebcb69dfb34"  # Lecture 2

    # Subject will be AUTO-EXTRACTED from PDF
    # You can override by passing a subject parameter if needed
    generate_english_comprehensive(
        upload_id=UPLOAD_ID,
        subject=None,  # None = auto-extract from PDF
        week_number=2
    )
