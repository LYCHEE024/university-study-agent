"""
Context Builder Service - Aggregate context from multiple sources

This service combines context from:
1. Highlighted text - User's immediate focus
2. Current page magic learning - Detailed explanation
3. Original PDF page - Raw source material
4. RAG related pages - Semantically similar content
5. Case study context - Multi-page narrative if applicable

Priority order: Highlighted text > Current page > PDF page > RAG related > Case study
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import json

from app.services.pdf_extractor_service import PDFExtractorService
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Service for aggregating context from multiple sources"""

    def __init__(
        self,
        pdf_extractor: PDFExtractorService,
        rag_service: RAGService
    ):
        """
        Initialize context builder

        Args:
            pdf_extractor: PDF extraction service
            rag_service: RAG service for semantic search
        """
        self.pdf_extractor = pdf_extractor
        self.rag_service = rag_service
        self.magic_learning_dir = Path("data/comprehensive_learning")
        logger.info("ContextBuilder initialized")

    async def build_context(
        self,
        highlighted_text: Optional[str],
        page_number: Optional[int],
        upload_id: str,
        doc_id: str,
        user_question: str,
        top_k: int = 3
    ) -> Dict[str, Any]:
        """
        Build comprehensive context from all sources

        Args:
            highlighted_text: Text highlighted by user
            page_number: Page number context
            upload_id: Upload ID
            doc_id: Magic learning document ID
            user_question: User's question
            top_k: Number of RAG results to retrieve

        Returns:
            Dictionary containing all context sources
        """
        try:
            context = {
                "highlighted_text": highlighted_text,
                "current_page": None,
                "original_pdf_page": None,
                "rag_related_content": [],
                "case_study_context": None
            }

            # 1. Load current page from magic learning document
            if page_number:
                context["current_page"] = self._load_magic_learning_page(
                    doc_id=doc_id,
                    page_number=page_number
                )

            # 2. Extract original PDF page
            if page_number:
                context["original_pdf_page"] = self.pdf_extractor.extract_page(
                    upload_id=upload_id,
                    page_number=page_number
                )

            # 3. RAG search for related content
            # Combine highlighted text and question for better search
            search_query = user_question
            if highlighted_text:
                search_query = f"{highlighted_text} {user_question}"

            rag_results = self.rag_service.retrieve_context(
                query=search_query,
                n_results=top_k
            )

            context["rag_related_content"] = self._format_rag_results(rag_results)

            # 4. Detect and load case study context if applicable
            if page_number and context["current_page"]:
                case_study = self._detect_case_study_context(
                    doc_id=doc_id,
                    page_number=page_number,
                    magic_learning_data=context["current_page"]
                )
                if case_study:
                    context["case_study_context"] = case_study

            logger.info(f"Built context for page {page_number} with {len(context['rag_related_content'])} RAG results")
            return context

        except Exception as e:
            logger.error(f"Error building context: {str(e)}")
            # Return minimal context on error
            return {
                "highlighted_text": highlighted_text,
                "current_page": None,
                "original_pdf_page": None,
                "rag_related_content": [],
                "case_study_context": None,
                "error": str(e)
            }

    def _load_magic_learning_page(
        self,
        doc_id: str,
        page_number: int
    ) -> Optional[Dict[str, Any]]:
        """
        Load specific page from magic learning JSON

        Args:
            doc_id: Document ID
            page_number: Page number to load

        Returns:
            Page data or None
        """
        try:
            # Query database to get the correct json_path
            from app.db.base import SessionLocal
            from app.db.models import ComprehensiveLearningDoc

            db = SessionLocal()
            try:
                doc_record = db.query(ComprehensiveLearningDoc).filter(
                    ComprehensiveLearningDoc.doc_id == doc_id
                ).first()

                if not doc_record or not doc_record.json_path:
                    logger.warning(f"Document record or json_path not found for doc_id: {doc_id}")
                    # Fallback to old behavior
                    json_file = self.magic_learning_dir / f"{doc_id}.json"
                else:
                    json_file = Path(doc_record.json_path)
            finally:
                db.close()

            if not json_file.exists():
                logger.warning(f"Magic learning file not found: {json_file}")
                return None

            # Load JSON
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Find the page
            pages = data.get("pages", [])
            for page in pages:
                if page.get("page_number") == page_number:
                    return {
                        "page_number": page_number,
                        "title": page.get("title", ""),
                        "content": page.get("content", ""),
                        "key_concepts": page.get("key_concepts", []),
                        "formulas": page.get("formulas", []),
                        "examples": page.get("examples", [])
                    }

            logger.warning(f"Page {page_number} not found in magic learning document")
            return None

        except Exception as e:
            logger.error(f"Error loading magic learning page: {str(e)}")
            return None

    def _format_rag_results(
        self,
        rag_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Format RAG search results

        Args:
            rag_results: Raw RAG results from retrieve_context

        Returns:
            Formatted results
        """
        formatted = []

        # Handle the structure returned by retrieve_context
        slides = rag_results.get("slides", [])

        for slide in slides:
            metadata = slide.get("metadata", {})
            formatted.append({
                "page": metadata.get("page_number", 0),
                "relevance": slide.get("relevance_score", 0.0),
                "snippet": slide.get("content", "")[:500],  # Limit snippet length
                "metadata": metadata
            })

        return formatted

    def _detect_case_study_context(
        self,
        doc_id: str,
        page_number: int,
        magic_learning_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Detect if current page is part of a case study and load full context

        Args:
            doc_id: Document ID
            page_number: Current page number
            magic_learning_data: Current page data

        Returns:
            Case study context or None
        """
        try:
            # Load full magic learning document
            json_file = self.magic_learning_dir / f"{doc_id}.json"

            if not json_file.exists():
                return None

            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Check if document has case study metadata
            case_studies = data.get("metadata", {}).get("case_studies", [])

            if not case_studies:
                return None

            # Find case study that includes current page
            for case_study in case_studies:
                start_page = case_study.get("start_page")
                end_page = case_study.get("end_page")

                if start_page and end_page and start_page <= page_number <= end_page:
                    # Load all pages in this case study
                    case_study_pages = []
                    pages = data.get("pages", [])

                    for page in pages:
                        page_num = page.get("page_number")
                        if start_page <= page_num <= end_page:
                            case_study_pages.append({
                                "page_number": page_num,
                                "title": page.get("title", ""),
                                "content": page.get("content", "")[:1000]  # Limit content length
                            })

                    return {
                        "name": case_study.get("name", "Unknown Case Study"),
                        "start_page": start_page,
                        "end_page": end_page,
                        "pages": case_study_pages,
                        "summary": case_study.get("summary", "")
                    }

            return None

        except Exception as e:
            logger.error(f"Error detecting case study context: {str(e)}")
            return None

    def format_context_for_llm(
        self,
        context: Dict[str, Any],
        max_length: int = 15000
    ) -> str:
        """
        Format context into a string for LLM prompt

        Args:
            context: Context dictionary
            max_length: Maximum length of formatted context

        Returns:
            Formatted context string
        """
        parts = []

        # Add header to emphasize this is course material
        parts.append("=" * 80)
        parts.append("📚 COURSE MATERIALS - Use this as your PRIMARY source")
        parts.append("=" * 80)
        parts.append("")

        # 1. Highlighted text (highest priority)
        if context.get("highlighted_text"):
            parts.append(f"**User's Highlighted Text:**\n{context['highlighted_text']}\n")

        # 2. Current page magic learning content
        if context.get("current_page"):
            page = context["current_page"]
            parts.append("=" * 40)
            parts.append(f"📖 MAGIC LEARNING EXPLANATION - Page {page.get('page_number')}")
            parts.append("=" * 40)
            parts.append(f"Title: {page.get('title', 'N/A')}")
            parts.append(f"\nDetailed Explanation:\n{page.get('content', 'N/A')[:5000]}\n")

            if page.get("key_concepts"):
                parts.append(f"Key Concepts: {', '.join(page['key_concepts'])}\n")

        # 3. Original PDF page
        if context.get("original_pdf_page"):
            pdf_page = context["original_pdf_page"]
            if pdf_page.get("success"):
                parts.append(f"**Original PDF Page ({pdf_page.get('page_number')}):**")
                parts.append(f"Text:\n{pdf_page.get('text', 'N/A')[:3000]}\n")

                if pdf_page.get("tables"):
                    parts.append(f"Tables: {len(pdf_page['tables'])} table(s) found\n")

        # 4. RAG related content
        if context.get("rag_related_content"):
            parts.append("**Related Content from Other Pages:**")
            for i, result in enumerate(context["rag_related_content"][:3], 1):
                parts.append(f"{i}. Page {result['page']} (relevance: {result['relevance']:.2f}):")
                parts.append(f"   {result['snippet'][:300]}...\n")

        # 5. Case study context
        if context.get("case_study_context"):
            case_study = context["case_study_context"]
            parts.append(f"**Case Study Context: {case_study['name']}**")
            parts.append(f"Pages {case_study['start_page']}-{case_study['end_page']}")
            if case_study.get("summary"):
                parts.append(f"Summary: {case_study['summary'][:500]}\n")

        # Join all parts
        formatted = "\n".join(parts)

        # Truncate if too long
        if len(formatted) > max_length:
            formatted = formatted[:max_length] + "\n\n[Context truncated due to length...]"

        return formatted

    def get_source_pages(self, context: Dict[str, Any]) -> List[int]:
        """
        Extract all source page numbers from context

        Args:
            context: Context dictionary

        Returns:
            List of page numbers
        """
        pages = set()

        # Current page
        if context.get("current_page"):
            pages.add(context["current_page"].get("page_number"))

        # Original PDF page
        if context.get("original_pdf_page"):
            pages.add(context["original_pdf_page"].get("page_number"))

        # RAG related pages
        for result in context.get("rag_related_content", []):
            if result.get("page"):
                pages.add(result["page"])

        # Case study pages
        if context.get("case_study_context"):
            case_study = context["case_study_context"]
            pages.add(case_study.get("start_page"))
            pages.add(case_study.get("end_page"))

        return sorted([p for p in pages if p is not None])
