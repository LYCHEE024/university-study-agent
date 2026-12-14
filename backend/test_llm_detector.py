"""
Test LLM-Assisted Semantic Detector
"""
import sys
from pathlib import Path
import asyncio

sys.path.insert(0, str(Path(__file__).parent))

from app.services.llm_semantic_detector import LLMSemanticDetector
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService


async def test_llm_detector():
    """Test LLM-assisted semantic detector"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("LLM-ASSISTED SEMANTIC DETECTOR TEST")
    print("=" * 80)

    # Process PDF
    print(f"\n📄 Processing PDF: {pdf_path}")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    print(f"✅ Processed {len(processed_data['pages'])} pages")

    # Analyze with LLM detector
    print(f"\n🤖 Analyzing with LLM-assisted semantic detection...")
    print("⏳ This will take a few minutes as LLM analyzes each page...")

    detector = LLMSemanticDetector()
    relationships = await detector.analyze_document(processed_data)

    print("\n" + "=" * 80)
    print("LLM ANALYSIS RESULTS")
    print("=" * 80)

    # Overall statistics
    print(f"\n📊 Overall Statistics:")
    print(f"  - Pages classified: {len(relationships['page_types'])}")
    print(f"  - Total relationships: {sum(len(v) for v in relationships['page_relationships'].values()) // 2}")
    print(f"  - Topic clusters: {len(relationships['topic_clusters'])}")

    # Show page types for pages 25-35
    print(f"\n📑 Page Types (pages 25-35):")
    for page_num in range(25, 36):
        if page_num in relationships['page_types']:
            page_type = relationships['page_types'][page_num]
            print(f"  - Page {page_num}: {page_type}")

    # Check page 25 relationships
    print(f"\n" + "=" * 80)
    print("PAGE 25 RELATIONSHIPS (The problematic page)")
    print("=" * 80)

    page_25_related = detector.get_related_pages(25, relationships, min_confidence=0.3)
    print(f"\n🔗 Page 25 related pages (confidence ≥ 0.3):")
    for related_page, confidence in page_25_related[:10]:
        page_type = relationships['page_types'].get(related_page, 'unknown')
        print(f"  - Page {related_page} ({page_type}): {confidence:.2f}")

    if any(p == 32 for p, _ in page_25_related):
        confidence = next(c for p, c in page_25_related if p == 32)
        print(f"\n✅ SUCCESS: Page 25 IS connected to Page 32! (confidence: {confidence:.2f})")
    else:
        print(f"\n❌ ISSUE: Page 25 is NOT connected to Page 32")

    # Check page 32 relationships
    print(f"\n" + "=" * 80)
    print("PAGE 32 RELATIONSHIPS (Answer table page)")
    print("=" * 80)

    page_32_related = detector.get_related_pages(32, relationships, min_confidence=0.3)
    print(f"\n🔗 Page 32 related pages (confidence ≥ 0.3):")
    for related_page, confidence in page_32_related[:10]:
        page_type = relationships['page_types'].get(related_page, 'unknown')
        print(f"  - Page {related_page} ({page_type}): {confidence:.2f}")

    if any(p == 25 for p, _ in page_32_related):
        confidence = next(c for p, c in page_32_related if p == 25)
        print(f"\n✅ SUCCESS: Page 32 IS connected to Page 25! (confidence: {confidence:.2f})")
    else:
        print(f"\n❌ ISSUE: Page 32 is NOT connected to Page 25")

    # Show topic clusters containing pages 25 or 32
    print(f"\n" + "=" * 80)
    print("TOPIC CLUSTERS CONTAINING PAGES 25 OR 32")
    print("=" * 80)

    relevant_clusters = []
    for cluster in relationships['topic_clusters']:
        if 25 in cluster or 32 in cluster:
            relevant_clusters.append(cluster)

    if relevant_clusters:
        print(f"\n✅ Found {len(relevant_clusters)} relevant clusters:")
        for i, cluster in enumerate(relevant_clusters, 1):
            has_25 = 25 in cluster
            has_32 = 32 in cluster
            both = has_25 and has_32

            print(f"\n  Cluster {i}: Pages {cluster[0]}-{cluster[-1]} ({len(cluster)} pages)")
            print(f"    Contains page 25: {'✅' if has_25 else '❌'}")
            print(f"    Contains page 32: {'✅' if has_32 else '❌'}")
            if both:
                print(f"    ⭐ Both pages 25 and 32 are in this cluster!")
            print(f"    Pages: {cluster[:15]}{'...' if len(cluster) > 15 else ''}")
    else:
        print(f"\n❌ No clusters found containing pages 25 or 32")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    # Summary
    print("\n📋 SUMMARY:")
    if any(p == 32 for p, _ in page_25_related):
        print("  ✅ LLM detection WORKING: Pages 25 and 32 are connected")
        print(f"  ✅ Using LLM to understand semantic relationships")
        print("  ✅ Ready for integration!")
    else:
        print("  ❌ LLM detection needs adjustment")
        print("  ❌ Pages 25 and 32 not being connected")

    return relationships


if __name__ == "__main__":
    relationships = asyncio.run(test_llm_detector())
