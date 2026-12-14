"""
Test LLM-based detection integration with generator
Verify dynamic context windows work correctly
"""
import sys
from pathlib import Path
import asyncio

sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.deepseek_service import DeepSeekService
from app.services.image_descriptor import ImageDescriptor
from app.services.bilingual_generator_async import AsyncBilingualGenerator


async def test_llm_integration():
    """Test new LLM-based dynamic context windows"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("LLM-BASED DETECTION INTEGRATION TEST")
    print("=" * 80)

    # Process PDF
    print("\n📄 Processing PDF...")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)
    print(f"✅ {len(processed_data['pages'])} pages processed")

    # Initialize generator with LLM detection
    print("\n🤖 Initializing bilingual generator with LLM detection...")
    llm_service = DeepSeekService()
    image_descriptor = ImageDescriptor(llm_service)
    generator = AsyncBilingualGenerator(
        llm_service=llm_service,
        image_descriptor=image_descriptor,
        max_concurrent=10
    )
    print("✅ Generator initialized")

    # Test batch generation on critical pages (24-35, includes page 25 & 32)
    print("\n🧪 Testing batch generation on pages 24-35...")
    test_pages = [p for p in processed_data['pages'] if 24 <= p['page_number'] <= 35]

    # Create page maps (simple version for test)
    page_maps = []
    for page in test_pages:
        page_maps.append({
            'page_number': page['page_number'],
            'title': f"Page {page['page_number']}",
            'blocks': []
        })

    # Context
    context = {
        'subject': 'Management Accounting',
        'week_number': 1,
        'language': 'Chinese',
        'student_level': 'undergraduate',
        'previous_pages': []
    }

    # Generate!
    print("\n▶️ Starting generation...")
    results = await generator.generate_pages_batch_async(
        page_maps, processed_data, context
    )

    print("\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)

    print(f"\n✅ Generated {len(results)} pages")

    # Check critical pages
    page_25_result = next((r for r in results if r['page_number'] == 25), None)
    page_32_result = next((r for r in results if r['page_number'] == 32), None)

    if page_25_result:
        page_type = generator.page_classifications.get(25, 'unknown')
        print(f"\n⭐ Page 25: Classified as '{page_type}'")
        print(f"   Generated {page_25_result['word_count']} words")

    if page_32_result:
        page_type = generator.page_classifications.get(32, 'unknown')
        print(f"\n⭐ Page 32: Classified as '{page_type}'")
        print(f"   Generated {page_32_result['word_count']} words")

    # Show all classifications for test pages
    print("\n📊 Page Classifications (24-35):")
    for page_num in range(24, 36):
        classification = generator.page_classifications.get(page_num, 'unknown')
        marker = "⭐" if page_num in [25, 32] else "  "
        print(f"  {marker} Page {page_num}: {classification}")

    # Show dynamic context windows used
    print("\n🔍 Dynamic Context Windows:")
    for page_num in [25, 32]:
        page_type = generator.page_classifications.get(page_num, 'unknown')
        start, end = generator._determine_context_window(page_num, page_type, 65)
        print(f"  Page {page_num} ({page_type}): pages {start}-{end}")

        if page_num == 25:
            if start <= 32 <= end:
                print(f"    ✅ Page 32 IS VISIBLE from page 25!")
            else:
                print(f"    ❌ Page 32 NOT VISIBLE from page 25")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    return results


if __name__ == "__main__":
    results = asyncio.run(test_llm_integration())
