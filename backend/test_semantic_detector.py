"""
Test semantic relationship detection on the current PDF
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.semantic_relationship_detector import SemanticRelationshipDetector
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService


def test_semantic_detection():
    """Test semantic relationship detection"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("SEMANTIC RELATIONSHIP DETECTION TEST")
    print("=" * 80)

    # Process PDF
    print(f"\n📄 Processing PDF: {pdf_path}")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    print(f"✅ Processed {len(processed_data['pages'])} pages")

    # Analyze semantic relationships
    print(f"\n🧠 Analyzing semantic relationships...")
    detector = SemanticRelationshipDetector()
    relationships = detector.analyze_document(processed_data)

    print("\n" + "=" * 80)
    print("SEMANTIC ANALYSIS RESULTS")
    print("=" * 80)

    # Overall statistics
    print(f"\n📊 Overall Statistics:")
    print(f"  - Shared number groups: {len(relationships['shared_numbers'])}")
    print(f"  - Shared figure references: {len(relationships['shared_figures'])}")
    print(f"  - Cross-references: {len(relationships['cross_references'])}")
    print(f"  - Topic clusters: {len(relationships['topic_clusters'])}")

    # Check page 25 relationships
    print(f"\n" + "=" * 80)
    print("PAGE 25 RELATIONSHIPS (The problematic page)")
    print("=" * 80)

    page_25_related = relationships['page_relationships'].get(25, [])
    print(f"\n🔗 Page 25 is related to: {page_25_related}")

    if 32 in page_25_related:
        print(f"✅ SUCCESS: Page 25 IS connected to Page 32! (answer table page)")
    else:
        print(f"❌ ISSUE: Page 25 is NOT connected to Page 32")

    # Check page 32 relationships
    print(f"\n" + "=" * 80)
    print("PAGE 32 RELATIONSHIPS (Answer table page)")
    print("=" * 80)

    page_32_related = relationships['page_relationships'].get(32, [])
    print(f"\n🔗 Page 32 is related to: {page_32_related}")

    if 25 in page_32_related:
        print(f"✅ SUCCESS: Page 32 IS connected to Page 25!")
    else:
        print(f"❌ ISSUE: Page 32 is NOT connected to Page 25")

    # Find shared numbers between pages 25 and 32
    print(f"\n" + "=" * 80)
    print("SHARED NUMBERS BETWEEN PAGES 25 & 32")
    print("=" * 80)

    shared_nums = []
    for number, pages in relationships['shared_numbers'].items():
        if 25 in pages and 32 in pages:
            shared_nums.append((number, sorted(list(pages))))

    if shared_nums:
        print(f"\n✅ Found {len(shared_nums)} shared numbers:")
        for num, pages in sorted(shared_nums, key=lambda x: len(x[0]), reverse=True):
            print(f"  - {num}: appears on pages {pages}")
    else:
        print(f"\n❌ No shared numbers found between pages 25 and 32")

    # Check shared figures
    print(f"\n" + "=" * 80)
    print("SHARED FIGURES BETWEEN PAGES 25 & 32")
    print("=" * 80)

    shared_figs = []
    for fig, pages in relationships['shared_figures'].items():
        if 25 in pages and 32 in pages:
            shared_figs.append((fig, sorted(list(pages))))

    if shared_figs:
        print(f"\n✅ Found {len(shared_figs)} shared figures:")
        for fig, pages in shared_figs:
            print(f"  - {fig}: referenced on pages {pages}")
    else:
        print(f"\n⚠️  No shared figures found between pages 25 and 32")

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
            print(f"    Pages: {cluster[:10]}{'...' if len(cluster) > 10 else ''}")
    else:
        print(f"\n❌ No clusters found containing pages 25 or 32")

    # Test smart boundary detection
    print(f"\n" + "=" * 80)
    print("SMART BOUNDARY TEST: Where should tranche split after page 30?")
    print("=" * 80)

    # Test if page 30 is a good split point
    is_good_split_30 = detector.should_split_tranche_here(30, relationships, next_n_pages=10)
    print(f"\nPage 30 as boundary: {'✅ Good' if is_good_split_30 else '❌ Not recommended'}")

    # Find best split point near page 30
    best_split = None
    for candidate in range(25, 36):
        if detector.should_split_tranche_here(candidate, relationships, next_n_pages=10):
            best_split = candidate
            break

    if best_split:
        print(f"Best split point near page 30: Page {best_split}")
        if best_split < 25:
            print(f"  → Would keep pages 25-32 together ✅")
        elif best_split >= 32:
            print(f"  → Would keep pages 25-32 together ✅")
        else:
            print(f"  → Would split pages 25 and 32 ❌")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    # Summary
    print("\n📋 SUMMARY:")
    if 32 in page_25_related:
        print("  ✅ Semantic detection WORKING: Pages 25 and 32 are connected")
        print(f"  ✅ Shared {len(shared_nums)} numbers between them")
        print("  ✅ Ready for integration!")
    else:
        print("  ❌ Semantic detection needs adjustment")
        print("  ❌ Pages 25 and 32 not being connected")

    return relationships


if __name__ == "__main__":
    relationships = test_semantic_detection()
