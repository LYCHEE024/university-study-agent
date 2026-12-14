"""
Test the comprehensive learning system end-to-end

This script tests:
1. PDF comprehensive processing
2. Content mapping
3. Comprehensive document generation
4. Coverage verification
"""

import sys
from pathlib import Path

# Add the backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.content_mapper import ContentMapper
from app.services.comprehensive_generator import ComprehensiveGenerator
from app.services.coverage_verifier import CoverageVerifier
from app.services.image_descriptor import ImageDescriptor
from app.services.deepseek_service import DeepSeekService
import json
import time


def test_comprehensive_system(pdf_path: str, max_pages: int = 3):
    """
    Test comprehensive learning system with a limited number of pages

    Args:
        pdf_path: Path to test PDF
        max_pages: Maximum number of pages to process (for testing)
    """
    print("=" * 80)
    print("COMPREHENSIVE LEARNING SYSTEM TEST")
    print("=" * 80)
    print()

    # Initialize services
    print("1. Initializing services...")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service=ocr_service)
    content_mapper = ContentMapper()
    coverage_verifier = CoverageVerifier()
    deepseek_service = DeepSeekService()
    image_descriptor = ImageDescriptor(llm_service=deepseek_service)

    comprehensive_generator = ComprehensiveGenerator(
        llm_service=deepseek_service,
        image_descriptor=image_descriptor,
        rag_service=None  # Optional for this test
    )

    print("   ✓ All services initialized")
    print()

    # Step 1: Process PDF comprehensively
    print("2. Processing PDF comprehensively...")
    start_time = time.time()

    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    # Limit to max_pages for testing
    processed_data['pages'] = processed_data['pages'][:max_pages]

    processing_time = time.time() - start_time

    print(f"   ✓ Processed {len(processed_data['pages'])} pages in {processing_time:.1f}s")
    print(f"   - Total content blocks: {sum(len(p['content_blocks']) for p in processed_data['pages'])}")
    print()

    # Step 2: Create content map
    print("3. Creating content map...")
    content_map = content_mapper.map_content(processed_data)

    doc_info = content_map['document_info']
    print(f"   ✓ Content map created")
    print(f"   - Total pages: {doc_info['total_pages']}")
    print(f"   - Total blocks: {doc_info['total_blocks']}")
    print(f"   - Has images: {doc_info['has_images']}")
    print(f"   - Has formulas: {doc_info['has_formulas']}")
    print()

    # Step 3: Generate comprehensive document
    print("4. Generating comprehensive learning document...")
    print(f"   NOTE: Processing {max_pages} pages (this may take a few minutes)")
    print()

    gen_start = time.time()

    comprehensive_doc = comprehensive_generator.generate_comprehensive_document(
        content_map=content_map,
        processed_data=processed_data,
        subject="EF5050: Derivatives & Risk Management",
        week_number=4,
        student_level="intermediate",
        language="en"
    )

    gen_time = time.time() - gen_start

    print(f"   ✓ Document generated in {gen_time:.1f}s")
    print(f"   - Pages explained: {len(comprehensive_doc['pages'])}")
    total_words = sum(p.get('word_count', 0) for p in comprehensive_doc['pages'])
    print(f"   - Total words generated: {total_words:,}")
    print()

    # Step 4: Verify coverage
    print("5. Verifying content coverage...")
    coverage_report = coverage_verifier.verify_coverage(
        content_map=content_map,
        generated_document=comprehensive_doc
    )

    print(f"   ✓ Coverage verification complete")
    print(f"   - Overall coverage: {coverage_report['overall_coverage']:.1f}%")
    print(f"   - Total items: {coverage_report['summary']['total_items']}")
    print(f"   - Covered items: {coverage_report['summary']['covered_items']}")
    print(f"   - Missing items: {coverage_report['summary']['missing_items']}")
    print(f"   - Status: {'PASSED ✓' if coverage_report['passed'] else 'FAILED ✗'}")
    print()

    # Display warnings
    if coverage_report['warnings']:
        print("   Warnings:")
        for warning in coverage_report['warnings']:
            print(f"     ⚠ {warning}")
        print()

    # Step 5: Save test results
    print("6. Saving test results...")

    output_dir = Path("./test_output")
    output_dir.mkdir(exist_ok=True)

    # Save comprehensive doc
    doc_path = output_dir / "comprehensive_doc_test.json"
    with doc_path.open('w', encoding='utf-8') as f:
        json.dump(comprehensive_doc, f, indent=2, ensure_ascii=False)

    # Save coverage report
    coverage_path = output_dir / "coverage_report_test.json"
    with coverage_path.open('w', encoding='utf-8') as f:
        json.dump(coverage_report, f, indent=2, ensure_ascii=False)

    # Generate markdown
    md_content = generate_simple_markdown(comprehensive_doc)
    md_path = output_dir / "comprehensive_doc_test.md"
    with md_path.open('w', encoding='utf-8') as f:
        f.write(md_content)

    print(f"   ✓ Results saved to {output_dir}/")
    print(f"     - JSON: {doc_path.name}")
    print(f"     - Markdown: {md_path.name}")
    print(f"     - Coverage: {coverage_path.name}")
    print()

    # Summary
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Pages Processed: {len(processed_data['pages'])}")
    print(f"Content Blocks: {doc_info['total_blocks']}")
    print(f"Words Generated: {total_words:,}")
    print(f"Coverage: {coverage_report['overall_coverage']:.1f}%")
    print(f"Processing Time: {processing_time:.1f}s")
    print(f"Generation Time: {gen_time:.1f}s")
    print(f"Total Time: {processing_time + gen_time:.1f}s")
    print()

    if coverage_report['passed']:
        print("✅ TEST PASSED - 100% Coverage Achieved!")
    else:
        print("⚠️  TEST WARNING - Coverage below 100%")
        print(f"Missing {coverage_report['summary']['missing_items']} items")

    print("=" * 80)

    return comprehensive_doc, coverage_report


def generate_simple_markdown(doc: dict) -> str:
    """Generate simple markdown for testing"""
    lines = []

    metadata = doc.get('metadata', {})
    lines.append(f"# {metadata.get('subject', 'Test Document')}")
    lines.append(f"**Week**: {metadata.get('week_number', 'N/A')}")
    lines.append(f"**Student Level**: {metadata.get('student_level', 'N/A')}")
    lines.append("")

    # Prerequisites
    prereq = doc.get('prerequisites', '')
    if prereq:
        lines.append("## Prerequisites")
        lines.append(prereq)
        lines.append("")

    # Pages
    for page in doc.get('pages', []):
        lines.append(f"## Page {page['page_number']}: {page['title']}")
        lines.append("")
        lines.append(page['content'])
        lines.append("")
        lines.append("---")
        lines.append("")

    # Summary
    summary = doc.get('summary', '')
    if summary:
        lines.append("## Summary")
        lines.append(summary)
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    # Use the test PDF from uploads
    pdf_path = "data/uploads/8d7c3e14-f7f2-4bac-9560-afdf72e19152.pdf"

    if not Path(pdf_path).exists():
        print(f"Error: Test PDF not found at {pdf_path}")
        print("Please upload a PDF first or update the path")
        sys.exit(1)

    print(f"Testing with PDF: {pdf_path}")
    print(f"Processing first 3 pages only (for quick testing)")
    print()

    try:
        doc, coverage = test_comprehensive_system(pdf_path, max_pages=3)
        print()
        print("Test completed successfully!")

    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
