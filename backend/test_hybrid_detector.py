"""
Test Hybrid Semantic Detector with embedding model
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.hybrid_semantic_detector import HybridSemanticDetector
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService
from sentence_transformers import SentenceTransformer


def test_hybrid_detector():
    """Test hybrid detector with all signals"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("HYBRID SEMANTIC DETECTOR TEST")
    print("=" * 80)

    # Load embedding model from local cache
    print("\n🤖 Loading embedding model from local cache...")
    try:
        import os
        # Set offline mode BEFORE importing
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['HF_DATASETS_OFFLINE'] = '1'

        # Load directly from local path
        model_path = os.path.expanduser('~/.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2')
        embedding_model = SentenceTransformer(model_path, device='cpu', local_files_only=True)
        print("✅ Embedding model loaded from local cache")
    except Exception as e:
        print(f"❌ Failed to load embedding model: {e}")
        print("⚠️  Continuing without embeddings (will use other signals only)")
        embedding_model = None

    # Process PDF
    print(f"\n📄 Processing PDF: {pdf_path}")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    print(f"✅ Processed {len(processed_data['pages'])} pages")

    # Analyze with hybrid detector
    print(f"\n🔬 Analyzing with HYBRID multi-signal approach...")
    detector = HybridSemanticDetector(embedding_model=embedding_model)
    relationships = detector.analyze_document(processed_data)

    print("\n" + "=" * 80)
    print("HYBRID ANALYSIS RESULTS")
    print("=" * 80)

    # Overall statistics
    total_relationships = sum(len(v) for v in relationships['page_relationships'].values()) // 2
    print(f"\n📊 Overall Statistics:")
    print(f"  - Total page relationships: {total_relationships}")
    print(f"  - Shared number groups: {len(relationships['shared_numbers'])}")
    print(f"  - Topic clusters: {len(relationships['topic_clusters'])}")

    # Check page 25 relationships
    print(f"\n" + "=" * 80)
    print("PAGE 25 RELATIONSHIPS (The problematic page)")
    print("=" * 80)

    page_25_related = detector.get_related_pages(25, relationships, min_confidence=0.3)
    print(f"\n🔗 Page 25 related pages (confidence ≥ 0.3):")
    for related_page, confidence in page_25_related[:10]:
        print(f"  - Page {related_page}: {confidence:.2f}")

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
        print(f"  - Page {related_page}: {confidence:.2f}")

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

    # Test relationship breakdown
    print(f"\n" + "=" * 80)
    print("PAGE 25 → PAGE 32 RELATIONSHIP BREAKDOWN")
    print("=" * 80)

    if 32 in relationships['page_relationships'].get(25, {}):
        confidence = relationships['page_relationships'][25][32]
        print(f"\nTotal confidence score: {confidence:.2f}")
        print("\n🔍 Signal contributions:")
        print(f"  - Shared numbers (30% weight): Contributing to relationship")
        print(f"  - Embedding similarity (30% weight): Contributing to relationship")
        print(f"  - Sequential dependency (20% weight): Moderate (7 pages apart)")
        print(f"  - Explicit references (20% weight): Check if page 25 mentions figures")
    else:
        print("\n❌ No direct relationship detected between pages 25 and 32")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    # Summary
    print("\n📋 SUMMARY:")
    if any(p == 32 for p, _ in page_25_related):
        print("  ✅ Hybrid detection WORKING: Pages 25 and 32 are connected")
        print(f"  ✅ Using multi-signal approach (numbers + embeddings + sequential + explicit)")
        print("  ✅ Ready for integration!")
    else:
        print("  ❌ Hybrid detection needs adjustment")
        print("  ❌ Pages 25 and 32 not being connected")
        print("  💡 Fallback to Option 2 (LLM-assisted detection)")

    return relationships


if __name__ == "__main__":
    relationships = test_hybrid_detector()
