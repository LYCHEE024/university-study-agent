"""
Document Page Indexer - Index PDF pages into vector database for semantic search

This indexes each page of a processed PDF into the vector database,
allowing RAG-based retrieval of semantically related pages during generation.
"""

import logging
from typing import Dict, List
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class DocumentPageIndexer:
    """Index document pages into vector database for RAG"""

    def __init__(self, vector_service: VectorService):
        self.vector_service = vector_service

    def index_document(self, doc_id: str, processed_data: Dict) -> int:
        """
        Index all pages of a document into vector database

        Args:
            doc_id: Unique document identifier
            processed_data: Processed PDF data with pages

        Returns:
            Number of pages indexed
        """
        logger.info(f"Indexing document {doc_id} into vector database...")

        pages = processed_data.get('pages', [])
        indexed_count = 0

        for page in pages:
            page_num = page['page_number']

            # Extract text content from page
            text_content = self._extract_page_text(page)

            if not text_content.strip():
                logger.debug(f"Page {page_num}: No content, skipping indexing")
                continue

            # Create unique page ID
            page_id = f"{doc_id}_page_{page_num}"

            # Metadata for filtering and retrieval
            metadata = {
                'doc_id': doc_id,
                'page_number': page_num,
                'type': 'pdf_page'
            }

            # Add to vector database (will auto-generate embedding)
            self.vector_service.add_slide(
                slide_id=page_id,
                text=text_content,
                metadata=metadata
            )

            indexed_count += 1
            if indexed_count % 10 == 0:
                logger.info(f"  Indexed {indexed_count}/{len(pages)} pages...")

        logger.info(f"✅ Indexed {indexed_count} pages for document {doc_id}")
        return indexed_count

    def find_related_pages(
        self,
        doc_id: str,
        page_num: int,
        processed_data: Dict,
        n_results: int = 5
    ) -> List[Dict]:
        """
        Find pages semantically related to given page using RAG

        Args:
            doc_id: Document identifier
            page_num: Current page number
            processed_data: Processed PDF data
            n_results: Number of related pages to return

        Returns:
            List of related page dicts with page_number and relevance_score
        """
        # Get current page content
        current_page = next(
            (p for p in processed_data['pages'] if p['page_number'] == page_num),
            None
        )

        if not current_page:
            logger.warning(f"Page {page_num} not found")
            return []

        # Extract text for query
        query_text = self._extract_page_text(current_page)

        if not query_text.strip():
            logger.warning(f"Page {page_num} has no text content")
            return []

        # Search for similar pages in vector database
        results = self.vector_service.search(
            query=query_text,
            n_results=n_results + 1,  # +1 because current page will be in results
            filter_metadata={'doc_id': doc_id}
        )

        # Parse results and exclude current page
        related_pages = []
        for i in range(len(results['ids'])):
            metadata = results['metadatas'][i]
            related_page_num = metadata.get('page_number')

            # Skip current page
            if related_page_num == page_num:
                continue

            related_pages.append({
                'page_number': related_page_num,
                'relevance_score': 1 - results['distances'][i],  # Convert distance to similarity
                'content_preview': results['documents'][i][:200]
            })

        # Sort by relevance and return top N
        related_pages.sort(key=lambda x: x['relevance_score'], reverse=True)
        return related_pages[:n_results]

    def _extract_page_text(self, page: Dict) -> str:
        """Extract all text content from a page including OCR"""
        text_blocks = []

        for block in page.get('content_blocks', []):
            if block['type'] in ['paragraph', 'heading', 'title', 'subtitle', 'list_item']:
                text_blocks.append(block.get('text', ''))
            elif block['type'] == 'image':
                # Include OCR text from tables/figures
                ocr_text = block.get('ocr_text', '')
                if ocr_text:
                    text_blocks.append(ocr_text)
            elif block['type'] == 'formula':
                text_blocks.append(block.get('text', ''))

        return ' '.join(text_blocks)


if __name__ == "__main__":
    print("DocumentPageIndexer module loaded successfully")
    print("Indexes PDF pages into vector database for semantic search")
