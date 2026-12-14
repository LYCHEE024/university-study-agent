"""
Test cross-tranche context fix
Verify page 25 can now access page 32 across tranche boundary
"""
import sys
from pathlib import Path
import asyncio

sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.deepseek_service import DeepSeekService
from app.services.image_descriptor import ImageDescriptor
from app.services.content_mapper import ContentMapper
from app.services.bilingual_generator_async import AsyncBilingualGenerator
from app.services.tranche_orchestrator import TrancheOrchestrator


async def test_cross_tranche():
    """Test cross-tranche context fix"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("CROSS-TRANCHE CONTEXT FIX TEST")
    print("=" * 80)

    # Process PDF
    print("\n📄 Processing PDF...")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)
    print(f"✅ {len(processed_data['pages'])} pages processed")

    # Create content map
    print("\n🗺️  Creating content map...")
    content_mapper = ContentMapper()
    content_map = content_mapper.map_content(processed_data)
    print(f"✅ Content map created")

    # Initialize services
    print("\n🤖 Initializing services...")
    llm_service = DeepSeekService()
    image_descriptor = ImageDescriptor(llm_service)
    async_generator = AsyncBilingualGenerator(
        llm_service=llm_service,
        image_descriptor=image_descriptor,
        max_concurrent=10
    )

    # Create orchestrator
    orchestrator = TrancheOrchestrator(
        comprehensive_generator=None,  # Not used in async mode
        content_mapper=content_mapper,
        tranche_size=30,
        async_generator=async_generator,
        max_concurrent=10
    )
    print("✅ Services initialized")

    # Split into tranches
    print("\n🔪 Splitting into tranches...")
    tranches = orchestrator.split_into_tranches(content_map, processed_data)
    print(f"✅ Created {len(tranches)} tranches")

    for i, tranche in enumerate(tranches):
        print(f"   Tranche {i+1}: Pages {tranche['start_page']}-{tranche['end_page']}")

    # Verify cross-tranche context
    print("\n🔍 Verifying cross-tranche context...")

    # Find tranche containing page 25
    tranche_1 = tranches[0]
    print(f"\nTranche 1 contains pages {tranche_1['start_page']}-{tranche_1['end_page']}")

    # Check if full_processed_data exists
    if 'full_processed_data' in tranche_1:
        full_data = tranche_1['full_processed_data']
        print(f"✅ Tranche has full_processed_data with {len(full_data['pages'])} pages")

        # Verify page 32 is accessible
        page_32 = next((p for p in full_data['pages'] if p['page_number'] == 32), None)
        if page_32:
            print(f"✅ Page 32 IS ACCESSIBLE from Tranche 1!")
            print(f"   Page 32 has {len(page_32['content_blocks'])} content blocks")
        else:
            print(f"❌ Page 32 NOT FOUND in full_processed_data")
    else:
        print(f"❌ Tranche missing full_processed_data field")

    # Test LLM classification
    print("\n🧠 Testing LLM classification...")
    await async_generator._classify_all_pages_async(processed_data)

    page_25_type = async_generator.page_classifications.get(25, 'unknown')
    page_32_type = async_generator.page_classifications.get(32, 'unknown')

    print(f"   Page 25: {page_25_type}")
    print(f"   Page 32: {page_32_type}")

    if page_25_type == 'question':
        print(f"✅ Page 25 correctly classified as question")
    else:
        print(f"⚠️  Page 25 classified as {page_25_type}")

    if page_32_type == 'answer':
        print(f"✅ Page 32 correctly classified as answer")
    else:
        print(f"⚠️  Page 32 classified as {page_32_type}")

    # Test dynamic context window
    print("\n🪟 Testing dynamic context window...")
    start, end = async_generator._determine_context_window(25, page_25_type, 65)
    print(f"   Page 25 ({page_25_type}) context window: pages {start}-{end}")

    if start <= 32 <= end:
        print(f"✅ Page 32 IS IN CONTEXT WINDOW!")
    else:
        print(f"❌ Page 32 NOT in context window (need {start}-{end}, page 32 is outside)")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    # Summary
    print("\n📊 SUMMARY:")
    if 'full_processed_data' in tranche_1 and page_32 and page_25_type == 'question' and start <= 32 <= end:
        print("✅ ALL CHECKS PASSED - Cross-tranche context fix is working!")
        print("   - Tranche 1 has full document access")
        print("   - Page 32 is accessible from Tranche 1")
        print("   - Page 25 correctly classified as question")
        print("   - Page 25 context window (22-35) includes page 32")
        return True
    else:
        print("❌ SOME CHECKS FAILED - Review output above")
        return False


if __name__ == "__main__":
    success = asyncio.run(test_cross_tranche())
    sys.exit(0 if success else 1)
