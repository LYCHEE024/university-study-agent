"""
Test Core Extraction

Extracts core explanations from existing Magic Learning content
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.core_extractor import CoreExtractor
from app.services.llm_service import LLMService
from app.db.base import SessionLocal
from app.db.models import ComprehensiveLearning
import json


def test_core_extraction(doc_id: str):
    """
    Test core extraction on existing Magic Learning document

    Args:
        doc_id: Document ID (e.g., "bilingual-comp-ad612f2d")
    """
    print(f"\n{'='*80}")
    print(f"Testing Core Extraction for: {doc_id}")
    print(f"{'='*80}\n")

    # Initialize services
    llm_service = LLMService()
    core_extractor = CoreExtractor(llm_service)

    # Load existing document from database
    db = SessionLocal()
    try:
        doc = db.query(ComprehensiveLearning).filter(
            ComprehensiveLearning.doc_id == doc_id
        ).first()

        if not doc:
            print(f"❌ Document not found: {doc_id}")
            return

        print(f"✅ Found document: {doc.subject} Week {doc.week_number}")
        print(f"   Total pages: {doc.metadata.get('total_pages', 'unknown')}")
        print(f"   Comprehensive content length: {len(doc.content)} characters\n")

        # Extract core from full document
        print("🔄 Extracting core explanations...")
        core_content = core_extractor.extract_core_from_document(doc.content)

        # Calculate statistics
        stats = core_extractor.get_coverage_stats(doc.content, core_content)

        print(f"\n{'='*80}")
        print("📊 Extraction Statistics:")
        print(f"{'='*80}")
        print(f"  Comprehensive: {stats['comprehensive_words']:,} words")
        print(f"  Core:          {stats['core_words']:,} words")
        print(f"  Compression:   {stats['compression_ratio']}")
        print(f"  Removed:       {stats['words_removed']:,} words")
        print(f"{'='*80}\n")

        # Save core content
        output_dir = "data/comprehensive_learning"
        os.makedirs(output_dir, exist_ok=True)

        core_filename = f"{output_dir}/{doc_id}_CORE.md"
        with open(core_filename, 'w', encoding='utf-8') as f:
            f.write(core_content)

        print(f"✅ Core content saved to: {core_filename}")

        # Save statistics
        stats_filename = f"{output_dir}/{doc_id}_CORE_stats.json"
        with open(stats_filename, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)

        print(f"✅ Statistics saved to: {stats_filename}")

        # Preview first 500 characters
        print(f"\n{'='*80}")
        print("📄 Core Content Preview (first 500 chars):")
        print(f"{'='*80}")
        print(core_content[:500])
        print("...")
        print(f"{'='*80}\n")

    finally:
        db.close()


if __name__ == "__main__":
    # Test with the existing bilingual document
    DOC_ID = "bilingual-comp-ad612f2d"

    print("\n" + "="*80)
    print("CORE EXTRACTION TEST")
    print("="*80)
    print("\nThis will:")
    print("1. Load existing Magic Learning document from database")
    print("2. Extract core explanations (30-40% of original)")
    print("3. Save core content to _CORE.md file")
    print("4. Show compression statistics")
    print("\n" + "="*80 + "\n")

    test_core_extraction(DOC_ID)

    print("\n" + "="*80)
    print("✅ CORE EXTRACTION TEST COMPLETED")
    print("="*80 + "\n")
