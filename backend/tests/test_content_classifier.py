"""
Test script to verify ContentClassifier integration

This script tests whether the ContentClassifier correctly filters
metadata blocks (course codes, instructors, page numbers) from
academic content blocks (formulas, concepts, definitions).
"""

import sys
sys.path.insert(0, '/Users/yuzhe/Desktop/university-study-agent/backend')

from app.services.content_classifier import ContentClassifier

def test_classification():
    """Test the content classifier with sample blocks"""

    classifier = ContentClassifier()

    # Sample content blocks from a typical title slide (Page 1)
    test_blocks = [
        {
            'text': 'EF5050: Derivatives & Risk Management',
            'type': 'title'
        },
        {
            'text': 'Instructor: James O\'Donovan',
            'type': 'subtitle'
        },
        {
            'text': 'Fall, 2025',
            'type': 'subtitle'
        },
        {
            'text': '1 / 78',
            'type': 'paragraph'
        },
        {
            'text': 'The Black-Scholes-Merton model is used to price European options. It assumes the underlying asset follows a geometric Brownian motion.',
            'type': 'paragraph'
        },
        {
            'text': 'C = S*N(d1) - K*e^(-rT)*N(d2)',
            'type': 'formula'
        },
        {
            'text': 'Definition: A derivative is a financial contract whose value is derived from an underlying asset.',
            'type': 'paragraph'
        }
    ]

    print("=" * 80)
    print("CONTENT CLASSIFIER TEST")
    print("=" * 80)
    print()

    # Classify blocks
    classified = classifier.classify_content_blocks(test_blocks, page_number=1)

    print("CLASSIFICATION RESULTS:")
    print("-" * 80)

    for i, block in enumerate(classified, 1):
        text_preview = block['text'][:60] + '...' if len(block['text']) > 60 else block['text']
        needs_explain = "✅ EXPLAIN" if block['needs_explanation'] else "❌ SKIP"

        print(f"\nBlock {i}: {block['type']}")
        print(f"  Text: \"{text_preview}\"")
        print(f"  Classification: {block['classification_type']} ({needs_explain})")
        print(f"  Reason: {block['classification_reason']}")

    print("\n" + "=" * 80)

    # Get summary
    summary = classifier.get_classification_summary(classified)

    print("CLASSIFICATION SUMMARY:")
    print("-" * 80)
    print(f"Total blocks: {summary['total_blocks']}")
    print(f"Academic blocks (will be explained): {summary['academic_blocks']}")
    print(f"Metadata blocks (will be skipped): {summary['metadata_blocks']}")

    if summary['metadata_blocks'] > 0:
        print("\nMetadata types detected:")
        for metadata_type, count in summary['metadata_types'].items():
            print(f"  - {metadata_type}: {count}")

    print("\n" + "=" * 80)

    # Get academic blocks only
    academic_only = classifier.get_academic_blocks_only(classified)

    print("ACADEMIC CONTENT (WILL BE SENT TO LLM):")
    print("-" * 80)

    for i, block in enumerate(academic_only, 1):
        text_preview = block['text'][:70] + '...' if len(block['text']) > 70 else block['text']
        print(f"{i}. [{block['type']}] {text_preview}")

    print("\n" + "=" * 80)
    print(f"✅ RESULT: {len(academic_only)}/{len(test_blocks)} blocks will be explained")
    print(f"⚡ TOKEN SAVINGS: ~{len(test_blocks) - len(academic_only)} blocks filtered out")
    print("=" * 80)

    # Verify expected behavior
    assert summary['metadata_blocks'] == 3, "Expected 3 metadata blocks (course code, instructor, page number)"
    assert summary['academic_blocks'] == 4, "Expected 4 academic blocks (BSM paragraph, formula, definition, Fall 2025)"

    print("\n✅ TEST PASSED: ContentClassifier is working correctly!")
    print()

if __name__ == "__main__":
    test_classification()
