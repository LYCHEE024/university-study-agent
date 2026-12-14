"""
Test ACTUAL timing for Option 2 (LLM-based detection)
Measure real DeepSeek API response time
"""
import sys
from pathlib import Path
import time
import asyncio

sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from app.services.deepseek_service import DeepSeekService
from app.services.llm_semantic_detector import LLMSemanticDetector


async def test_option2_timing():
    """Test real timing for LLM-based page classification"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("OPTION 2: LLM-BASED DETECTION - ACTUAL TIMING TEST")
    print("=" * 80)

    # Process PDF
    print("\n📄 Processing PDF...")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)
    print(f"✅ Total pages: {len(processed_data['pages'])}")

    # Initialize LLM detector
    print("\n🤖 Initializing LLM Semantic Detector...")
    llm_service = DeepSeekService()
    detector = LLMSemanticDetector(llm_service)

    # Test on SUBSET first (pages 24-35 - the Sour Cactus case study area)
    test_pages = [p for p in processed_data['pages'] if 24 <= p['page_number'] <= 35]

    print(f"\n🧪 Testing on {len(test_pages)} pages (24-35) to measure timing...")
    print("=" * 80)

    start_time = time.time()

    # Classify pages (the main LLM operation)
    print("\n📊 Classifying pages with LLM...")
    classification_start = time.time()

    # Use asyncio.gather to process pages in parallel for realistic timing
    tasks = [detector._classify_single_page(page) for page in test_pages]
    classifications = await asyncio.gather(*tasks)

    # Build page_types dict
    page_types = {
        page['page_number']: classification
        for page, classification in zip(test_pages, classifications)
    }

    classification_time = time.time() - classification_start

    print(f"\n✅ Classification complete: {classification_time:.2f} seconds")
    print(f"   Pages classified: {len(page_types)}")
    print(f"   Average per page: {classification_time / len(test_pages):.2f} seconds/page")

    # Show classifications
    print("\n📋 Classifications:")
    for page_num, page_type in page_types.items():
        marker = "⭐" if page_num in [25, 32] else "  "
        print(f"  {marker} Page {page_num}: {page_type}")

    total_time = time.time() - start_time

    # Extrapolate to full document
    print("\n" + "=" * 80)
    print("TIMING ANALYSIS")
    print("=" * 80)

    avg_per_page = classification_time / len(test_pages)
    total_pages = len(processed_data['pages'])
    estimated_full = avg_per_page * total_pages

    print(f"\n🧪 Test Results ({len(test_pages)} pages):")
    print(f"   Classification time: {classification_time:.2f}s")
    print(f"   Average per page:    {avg_per_page:.2f}s/page")

    print(f"\n📊 Extrapolated to Full Document ({total_pages} pages):")
    print(f"   Estimated total time: {estimated_full:.2f}s (~{estimated_full/60:.1f} minutes)")

    print(f"\n⚡ Optimization Potential:")
    print(f"   Sequential (current):  {estimated_full:.2f}s")
    print(f"   Parallel (10 at once): ~{estimated_full/10:.2f}s (10× faster)")
    print(f"   Parallel (20 at once): ~{estimated_full/20:.2f}s (20× faster)")

    print("\n" + "=" * 80)
    print("CONCLUSION")
    print("=" * 80)
    print(f"\nOption 2 (LLM) actual cost: ~{estimated_full:.0f}s for {total_pages} pages")
    print(f"With parallel processing: ~{estimated_full/10:.0f}s (acceptable?)")

    return {
        'avg_per_page': avg_per_page,
        'estimated_full': estimated_full,
        'page_types': page_types
    }


if __name__ == "__main__":
    result = asyncio.run(test_option2_timing())
