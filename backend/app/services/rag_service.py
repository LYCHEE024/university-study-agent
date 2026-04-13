"""
RAG Service - Retrieval Augmented Generation for context-aware responses
"""
from typing import List, Dict, Optional
import logging

from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class RAGService:
    """
    Service for Retrieval Augmented Generation
    Retrieves relevant context from slides to augment LLM responses
    """

    def __init__(self, vector_service: VectorService):
        """
        Initialize RAG service

        Args:
            vector_service: Vector service instance for semantic search
        """
        self.vector_service = vector_service
        logger.info("RAG service initialized")

    def retrieve_context(
        self,
        query: str,
        n_results: int = 3,
        week_id: Optional[str] = None,
        subject_id: Optional[str] = None
    ) -> Dict:
        """
        Retrieve relevant context for a query

        Args:
            query: User question or topic
            n_results: Number of relevant slides to retrieve
            week_id: Optional filter by week
            subject_id: Optional filter by subject

        Returns:
            Dict with retrieved context
        """
        # Build filter
        filter_metadata = {}
        if week_id:
            filter_metadata["week_id"] = week_id
        if subject_id:
            filter_metadata["subject_id"] = subject_id

        # Search for relevant slides
        results = self.vector_service.search(
            query=query,
            n_results=n_results,
            filter_metadata=filter_metadata if filter_metadata else None
        )

        # Format results
        context = {
            "query": query,
            "num_results": len(results["ids"]),
            "slides": []
        }

        for i in range(len(results["ids"])):
            context["slides"].append({
                "slide_id": results["ids"][i],
                "content": results["documents"][i],
                "metadata": results["metadatas"][i],
                "relevance_score": 1 - results["distances"][i]  # Convert distance to similarity
            })

        logger.info(f"Retrieved {len(results['ids'])} slides for query: {query[:50]}...")

        return context

    def build_prompt_with_context(
        self,
        user_question: str,
        context: Dict,
        system_instruction: Optional[str] = None
    ) -> str:
        """
        Build a prompt for LLM with retrieved context

        Args:
            user_question: User's question
            context: Retrieved context from RAG
            system_instruction: Optional system instruction

        Returns:
            Complete prompt with context
        """
        # Default system instruction
        if not system_instruction:
            system_instruction = (
                "You are a university teaching assistant. "
                "Use the provided slide content to answer the student's question. "
                "Be clear, accurate, and educational in your response."
            )

        # Build context section
        context_text = "\n\n".join([
            f"Slide {i+1} (Relevance: {slide['relevance_score']:.2f}):\n{slide['content']}"
            for i, slide in enumerate(context['slides'])
        ])

        # Build complete prompt
        prompt = f"""{system_instruction}

CONTEXT FROM LECTURE SLIDES:
{context_text}

STUDENT QUESTION:
{user_question}

Please provide a helpful answer based on the lecture content above."""

        return prompt

    def retrieve_for_highlighted_terms(
        self,
        highlighted_terms: List[str],
        current_slide_id: Optional[str] = None,
        n_results: int = 2
    ) -> Dict:
        """
        Retrieve context for highlighted terms

        Args:
            highlighted_terms: Terms the student highlighted
            current_slide_id: Current slide ID for additional context
            n_results: Number of results per term

        Returns:
            Dict with explanations for each term
        """
        explanations = {}

        for term in highlighted_terms:
            # Search for slides containing this term
            results = self.vector_service.search(
                query=term,
                n_results=n_results
            )

            if results["ids"]:
                explanations[term] = {
                    "definitions": [],
                    "related_slides": []
                }

                for i in range(len(results["ids"])):
                    explanations[term]["related_slides"].append({
                        "slide_id": results["ids"][i],
                        "content": results["documents"][i][:200] + "...",  # Preview
                        "metadata": results["metadatas"][i]
                    })

        return explanations

    def get_related_concepts(
        self,
        concept: str,
        week_id: Optional[str] = None,
        n_results: int = 5
    ) -> List[Dict]:
        """
        Find slides related to a concept

        Args:
            concept: Concept to find related content for
            week_id: Optional filter by week
            n_results: Number of related slides

        Returns:
            List of related slides
        """
        context = self.retrieve_context(
            query=concept,
            n_results=n_results,
            week_id=week_id
        )

        return context["slides"]

    def find_cross_week_connections(
        self,
        current_week_id: str,
        subject_id: str,
        n_results: int = 5
    ) -> Dict:
        """
        Find connections between current week and previous weeks

        Args:
            current_week_id: Current week ID
            subject_id: Subject ID
            n_results: Number of connections to find

        Returns:
            Dict with cross-week connections
        """
        # Get current week slides
        current_slides = self.vector_service.get_slides_by_week(current_week_id)

        if not current_slides:
            return {"connections": []}

        connections = []

        # For each slide in current week, find similar slides from other weeks
        for slide in current_slides[:3]:  # Limit to first 3 slides for performance
            similar = self.vector_service.find_similar_slides(
                slide_id=slide["id"],
                n_results=n_results,
                exclude_self=True
            )

            # Filter to slides from different weeks in same subject
            for i in range(len(similar["ids"])):
                metadata = similar["metadatas"][i]
                if metadata.get("subject_id") == subject_id and metadata.get("week_id") != current_week_id:
                    connections.append({
                        "from_slide": slide["id"],
                        "from_content": slide["document"][:100] + "...",
                        "to_slide": similar["ids"][i],
                        "to_content": similar["documents"][i][:100] + "...",
                        "to_week": metadata.get("week_number"),
                        "relevance": 1 - similar["distances"][i]
                    })

        # Sort by relevance
        connections.sort(key=lambda x: x["relevance"], reverse=True)

        return {
            "current_week_id": current_week_id,
            "connections": connections[:n_results]
        }

    def summarize_week_content(self, week_id: str) -> Dict:
        """
        Summarize content for a week

        Args:
            week_id: Week ID

        Returns:
            Dict with week summary
        """
        # Get all slides for the week
        slides = self.vector_service.get_slides_by_week(week_id)

        if not slides:
            return {
                "week_id": week_id,
                "total_slides": 0,
                "key_topics": [],
                "summary": "No content found for this week."
            }

        # TODO: Use LLM to generate actual summary
        # For now, return basic stats

        all_content = " ".join([slide["document"] for slide in slides])

        return {
            "week_id": week_id,
            "total_slides": len(slides),
            "total_words": len(all_content.split()),
            "slides_preview": [
                {
                    "slide_id": slide["id"],
                    "preview": slide["document"][:150] + "...",
                    "metadata": slide["metadata"]
                }
                for slide in slides[:5]  # First 5 slides
            ]
        }

    def answer_question_with_rag(
        self,
        question: str,
        week_id: Optional[str] = None,
        subject_id: Optional[str] = None,
        n_context_slides: int = 3
    ) -> Dict:
        """
        Answer a question using RAG

        Args:
            question: Student's question
            week_id: Optional filter by week
            subject_id: Optional filter by subject
            n_context_slides: Number of slides to retrieve for context

        Returns:
            Dict with retrieved context and prompt
        """
        # Retrieve relevant context
        context = self.retrieve_context(
            query=question,
            n_results=n_context_slides,
            week_id=week_id,
            subject_id=subject_id
        )

        # Build prompt
        prompt = self.build_prompt_with_context(
            user_question=question,
            context=context
        )

        return {
            "question": question,
            "context": context,
            "prompt": prompt,
            "ready_for_llm": True
        }
