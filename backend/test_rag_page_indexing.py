"""
Test RAG-based Page Relationship Detection

Index pages into vector database and test if page 25 retrieves page 32
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_page_indexer import DocumentPageIndexer
from app.services.vector_service import VectorService
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService


def test_rag_page_relationships():
    """Test if RAG can find page 25 → page 32 connection"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"
    doc_id = "test_doc_ad612f2d"

    print("=" * 80)
    print("RAG-BASED PAGE RELATIONSHIP TEST")
    print("=" * 80)

    # Process PDF
    print(f"\n📄 Processing PDF: {pdf_path}")
    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)
    print(f"✅ Processed {len(processed_data['pages'])} pages")

    # Initialize vector service
    print(f"\n🔧 Initializing Vector Service...")
    vector_service = VectorService(collection_name="test_page_relationships")
    print(f"✅ Vector service ready")

    # Initialize indexer
    indexer = DocumentPageIndexer(vector_service)

    # Index document pages
    print(f"\n📇 Indexing document pages into vector database...")
    indexed_count = indexer.index_document(doc_id, processed_data)
    print(f"✅ Indexed {indexed_count} pages")

    # Test: Find pages related to page 25
    print(f"\n" + "=" * 80)
    print("TEST: Finding pages related to Page 25")
    print("=" * 80)

    related_pages = indexer.find_related_pages(
        doc_id=doc_id,
        page_num=25,
        processed_data=processed_data,
        n_results=10
    )

    print(f"\n🔗 Top 10 pages related to Page 25 (by semantic similarity):")
    for i, page_info in enumerate(related_pages, 1):
        page_num = page_info['page_number']
        score = page_info['relevance_score']
        preview = page_info['content_preview'].replace('\n', ' ')[:100]

        marker = "⭐ ANSWER TABLE PAGE" if page_num == 32 else ""
        print(f"  {i}. Page {page_num}: {score:.3f} {marker}")
        print(f"     Preview: {preview}...")

    # Check if page 32 is in top results
    print(f"\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)

    page_32_found = any(p['page_number'] == 32 for p in related_pages)

    if page_32_found:
        page_32_info = next(p for p in related_pages if p['page_number'] == 32)
        rank = related_pages.index(page_32_info) + 1
        score = page_32_info['relevance_score']

        print(f"\n✅ SUCCESS: Page 32 found in related pages!")
        print(f"  - Rank: #{rank}")
        print(f"  - Relevance score: {score:.3f}")
        print(f"\n✅ RAG-based semantic understanding is WORKING!")
        print(f"  - When explaining page 25, RAG will retrieve page 32 as context")
        print(f"  - LLM will see the answer table and use correct values")

    else:
        print(f"\n❌ ISSUE: Page 32 NOT found in top 10 related pages")
        print(f"  - RAG may need tuning or page 25/32 content needs review")

    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    return related_pages


if __name__ == "__main__":
    related_pages = test_rag_page_relationships()
