"""
Test script for comprehensive PDF processing
"""
import sys
import json
from pathlib import Path

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService

def test_comprehensive_processing(pdf_path: str):
    """Test comprehensive PDF processing"""

    print("="*80)
    print("Testing Comprehensive PDF Processing")
    print("="*80)
    print(f"\nPDF File: {pdf_path}\n")

    # Initialize services
    print("Initializing services...")
    ocr_service = OCRService()
    processor = PDFProcessor(ocr_service=ocr_service)

    # Process PDF comprehensively
    print("\nProcessing PDF comprehensively...")
    result = processor.process_pdf_comprehensive(pdf_path)

    # Display summary
    summary = result['summary']
    print("\n" + "="*80)
    print("COMPREHENSIVE PROCESSING SUMMARY")
    print("="*80)
    print(f"Total Pages: {summary['total_pages']}")
    print(f"Total Content Blocks: {summary['total_content_blocks']}")
    print(f"Total Images: {summary['total_images']}")
    print(f"Total Formulas: {summary['total_formulas']}")
    print("="*80)

    # Display first 3 pages in detail
    print("\n" + "="*80)
    print("FIRST 3 PAGES DETAIL")
    print("="*80)

    for page in result['pages'][:3]:
        print(f"\n--- PAGE {page['page_number']}: {page['title']} ---")
        print(f"Content Blocks: {len(page['content_blocks'])}")
        print(f"Metadata:")
        print(f"  - Has Images: {page['metadata']['has_images']}")
        print(f"  - Has Formulas: {page['metadata']['has_formulas']}")
        print(f"  - Text Length: {page['metadata']['text_length']}")
        print(f"  - Technical Terms: {len(page['metadata']['technical_terms'])}")

        # Show first few blocks
        print(f"\nFirst 5 Content Blocks:")
        for i, block in enumerate(page['content_blocks'][:5], 1):
            block_type = block['type']
            if block_type == 'image':
                print(f"  {i}. [{block_type.upper()}] OCR: {block.get('ocr_text', '')[:50]}...")
                print(f"     Context Before: {block.get('context_before', '')[:50]}...")
            else:
                print(f"  {i}. [{block_type.upper()}] {block.get('text', '')[:80]}...")

        if page['metadata']['technical_terms']:
            print(f"\nTechnical Terms Found: {', '.join(page['metadata']['technical_terms'][:10])}")

    # Save sample output
    output_file = "comprehensive_test_output.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        # Save first 3 pages for inspection
        sample_data = {
            'summary': summary,
            'sample_pages': result['pages'][:3]
        }
        json.dump(sample_data, f, indent=2, ensure_ascii=False)

    print(f"\n\n✅ Sample output saved to: {output_file}")
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_pdf_comprehensive.py <pdf_file>")
        print("\nExample:")
        print("  python test_pdf_comprehensive.py data/uploads/L4_postclass.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]

    if not Path(pdf_path).exists():
        print(f"Error: File not found: {pdf_path}")
        sys.exit(1)

    test_comprehensive_processing(pdf_path)
