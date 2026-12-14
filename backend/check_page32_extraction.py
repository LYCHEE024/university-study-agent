"""
Check what was extracted from page 32 of the PDF
"""
import sys
import json
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService

def check_page_32_extraction():
    """Check what OCR text was extracted from page 32"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("CHECKING PAGE 32 EXTRACTION")
    print("=" * 80)

    # Initialize services
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)

    # Process PDF
    print(f"\n📄 Processing PDF: {pdf_path}")
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    # Find page 32
    page_32 = None
    for page in processed_data['pages']:
        if page['page_number'] == 32:
            page_32 = page
            break

    if not page_32:
        print("❌ Page 32 not found!")
        return

    print(f"\n✅ Found Page 32")
    print(f"Page number: {page_32['page_number']}")
    print(f"Total content blocks: {len(page_32['content_blocks'])}")

    # Analyze content blocks
    print(f"\n{'=' * 80}")
    print("CONTENT BLOCKS BREAKDOWN")
    print(f"{'=' * 80}")

    for i, block in enumerate(page_32['content_blocks'], 1):
        block_type = block.get('type', 'unknown')
        print(f"\n--- Block {i}: {block_type.upper()} ---")

        if block_type == 'image':
            ocr_text = block.get('ocr_text', '')
            print(f"OCR Text Length: {len(ocr_text)} characters")
            print(f"First 500 chars of OCR text:")
            print(ocr_text[:500])
            print(f"\nLast 500 chars of OCR text:")
            print(ocr_text[-500:] if len(ocr_text) > 500 else '')

        elif block_type in ['paragraph', 'heading', 'title', 'subtitle']:
            text = block.get('text', '')
            print(f"Text Length: {len(text)} characters")
            print(f"Text: {text[:300]}")

        elif block_type == 'formula':
            formula_text = block.get('text', '')
            print(f"Formula: {formula_text}")

    # Save full page 32 data to file for inspection
    output_file = "page_32_extraction_debug.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(page_32, f, indent=2, ensure_ascii=False)

    print(f"\n{'=' * 80}")
    print(f"✅ Full page 32 data saved to: {output_file}")
    print(f"{'=' * 80}")

if __name__ == "__main__":
    check_page_32_extraction()
