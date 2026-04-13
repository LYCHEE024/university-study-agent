"""
Chat Service - Main orchestrator for chatbot functionality

This service coordinates all chatbot components:
1. ConversationManager - Load/save conversation history
2. ContextBuilder - Aggregate context from multiple sources
3. ConfusionDetector - Analyze student confusion level
4. TeachingStyleAdapter - Select appropriate teaching style
5. DeepSeekService - Generate LLM response
"""

import logging
from typing import Dict, Optional, Any
from datetime import datetime
import uuid

from sqlalchemy.orm import Session

from app.services.conversation_manager import ConversationManager
from app.services.context_builder import ContextBuilder
from app.services.confusion_detector import ConfusionDetector
from app.services.teaching_style_adapter import TeachingStyleAdapter
from app.services.deepseek_service import DeepSeekService
from app.services.pdf_extractor_service import PDFExtractorService
from app.services.rag_service import RAGService
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class ChatService:
    """Main orchestrator for chatbot functionality"""

    def __init__(self):
        """Initialize chat service with all dependencies"""
        # Initialize services
        self.conversation_manager = ConversationManager()
        self.confusion_detector = ConfusionDetector()
        self.teaching_adapter = TeachingStyleAdapter()
        self.deepseek_service = DeepSeekService()

        # Initialize context builder dependencies
        self.pdf_extractor = PDFExtractorService()
        self.vector_service = VectorService()
        self.rag_service = RAGService(self.vector_service)
        self.context_builder = ContextBuilder(self.pdf_extractor, self.rag_service)

        logger.info("ChatService initialized with all dependencies")

    async def process_message(
        self,
        chat_id: str,
        upload_id: str,
        doc_id: str,
        message: str,
        highlighted_text: Optional[str],
        page_number: Optional[int],
        context: Optional[Dict[str, Any]],
        db: Session
    ) -> Dict[str, Any]:
        """
        Process a chat message and generate response

        Args:
            chat_id: Chat session ID
            upload_id: Upload ID
            doc_id: Magic learning document ID
            message: User's question
            highlighted_text: Optional highlighted text
            page_number: Optional page number context
            context: Optional additional context
            db: Database session

        Returns:
            Dictionary with response and metadata
        """
        try:
            logger.info(f"Processing message for chat {chat_id}")

            # Step 1: Load conversation history
            conversation_history = self.conversation_manager.get_conversation_history(
                chat_id=chat_id,
                db=db,
                max_turns=10
            )
            logger.info(f"Loaded {len(conversation_history)} previous messages")

            # Step 2: Build comprehensive context
            aggregated_context = await self.context_builder.build_context(
                highlighted_text=highlighted_text,
                page_number=page_number,
                upload_id=upload_id,
                doc_id=doc_id,
                user_question=message,
                top_k=3
            )
            logger.info("Built comprehensive context")

            # Safety check: ensure aggregated_context is not None
            if aggregated_context is None:
                logger.error("aggregated_context is None! This should never happen.")
                aggregated_context = {
                    "highlighted_text": highlighted_text,
                    "current_page": None,
                    "original_pdf_page": None,
                    "rag_related_content": [],
                    "case_study_context": None
                }

            # Log context quality for debugging
            context_has_magic_learning = bool(aggregated_context.get("current_page"))
            context_has_content = bool((aggregated_context.get("current_page") or {}).get("content"))
            content_length = len((aggregated_context.get("current_page") or {}).get("content", ""))
            logger.info(f"Context quality - Has magic learning: {context_has_magic_learning}, Has content: {context_has_content}, Content length: {content_length} chars")

            if not context_has_content:
                logger.warning("⚠️ No magic learning content in context! LLM may provide generic answers.")
            elif content_length < 500:
                logger.warning(f"⚠️ Context is very short ({content_length} chars). May not have enough information.")

            # Step 3: Detect confusion level
            confusion_result = self.confusion_detector.detect_confusion(
                question=message,
                highlighted_text=highlighted_text,
                conversation_history=conversation_history,
                use_llm=False  # Can enable LLM-based detection if needed
            )
            confusion_level = confusion_result["confusion_level"]
            logger.info(f"Detected confusion level: {confusion_level} (confidence: {confusion_result['confidence']:.2f})")

            # Step 4: Check for repeated confusion
            repeated_confusion_result = self.conversation_manager.detect_repeated_confusion(
                history=conversation_history,
                current_question=message
            )
            is_repeated = repeated_confusion_result["is_repeated"]

            # Step 5: Select teaching style
            teaching_style = self.teaching_adapter.select_teaching_style(
                confusion_level=confusion_level,
                conversation_history=conversation_history,
                repeated_confusion=is_repeated
            )
            logger.info(f"Selected teaching style: {teaching_style}")

            # Step 6: Format context and history for LLM
            formatted_context = self.context_builder.format_context_for_llm(
                context=aggregated_context,
                max_length=8000
            )

            # Log formatted context length
            logger.info(f"Formatted context length: {len(formatted_context)} chars")
            if len(formatted_context) < 500:
                logger.warning(f"⚠️ Formatted context is very short ({len(formatted_context)} chars). May not have enough information.")

            formatted_history = self.conversation_manager.format_history_for_llm(
                history=conversation_history,
                max_turns=5
            )

            # Step 7: Build teaching prompt
            teaching_prompt = self.teaching_adapter.build_teaching_prompt(
                teaching_style=teaching_style,
                context=formatted_context,
                question=message,
                conversation_history=formatted_history if conversation_history else None
            )

            # Step 8: Generate LLM response
            logger.info("Generating LLM response...")
            llm_result = await self.deepseek_service.chat_completion(
                messages=[
                    {"role": "user", "content": teaching_prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )

            # Extract the message content from the response
            llm_response = llm_result.get("choices", [{}])[0].get("message", {}).get("content", "")
            logger.info(f"Generated response ({len(llm_response)} chars)")

            # Step 9: Use static follow-up suggestions (skip second LLM call to reduce latency)
            follow_up_suggestions = [
                "这个概念的核心含义是什么？(Core Meaning)",
                "如何在实际中应用这个概念？(Practical Application)",
                "这个概念与其他相关概念有什么联系？(Related Concepts)"
            ]

            # Step 10: Extract source pages
            source_pages = self.context_builder.get_source_pages(aggregated_context)

            # Step 11: Build sources metadata
            sources = {
                "highlighted_page": page_number,
                "related_pages": source_pages,
                "rag_sources": aggregated_context.get("rag_related_content", [])
            }

            # Step 12: Calculate confidence (based on confusion detection confidence)
            confidence = confusion_result["confidence"]

            # Step 13: Save message to database
            message_id = self.conversation_manager.save_message(
                chat_id=chat_id,
                upload_id=upload_id,
                doc_id=doc_id,
                question=message,
                answer=llm_response,
                sources=sources,
                teaching_style=teaching_style,
                confusion_level=confusion_level,
                context_used=aggregated_context,
                follow_up_suggestions=follow_up_suggestions,
                confidence=confidence,
                page_number=page_number,
                highlighted_text=highlighted_text,
                db=db
            )
            logger.info(f"Saved message {message_id}")

            # Step 14: Build response
            response = {
                "chat_id": chat_id,
                "message_id": message_id,
                "response": llm_response,
                "teaching_style": teaching_style,
                "confusion_level": confusion_level,
                "sources": sources,
                "confidence": confidence,
                "follow_up_suggestions": follow_up_suggestions,
                "timestamp": datetime.utcnow().isoformat()
            }

            logger.info(f"Successfully processed message for chat {chat_id}")
            return response

        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            raise

    def create_chat_session(
        self,
        upload_id: str,
        doc_id: str,
        student_id: Optional[str],
        user_id: Optional[int],
        db: Session
    ) -> Dict[str, Any]:
        """
        Create a new chat session

        Args:
            upload_id: Upload ID
            doc_id: Magic learning document ID
            student_id: Optional student ID
            user_id: Optional user ID (for authentication)
            db: Database session

        Returns:
            Chat session information
        """
        try:
            # Generate chat ID
            chat_id = f"chat-{uuid.uuid4()}"

            # Create session
            session = self.conversation_manager.create_session(
                chat_id=chat_id,
                upload_id=upload_id,
                doc_id=doc_id,
                student_id=student_id,
                user_id=user_id,
                db=db
            )

            logger.info(f"Created chat session {chat_id}")

            return {
                "chat_id": session.chat_id,
                "upload_id": session.upload_id,
                "doc_id": session.doc_id,
                "created_at": session.created_at.isoformat(),
                "last_message_at": session.last_message_at.isoformat(),
                "total_messages": session.total_messages,
                "current_teaching_style": session.current_teaching_style,
                "student_progress": {
                    "confusion_trend": session.confusion_trend,
                    "topics_covered": session.topics_covered or []
                }
            }

        except Exception as e:
            logger.error(f"Error creating chat session: {str(e)}", exc_info=True)
            raise

    def get_chat_history(
        self,
        chat_id: str,
        db: Session,
        max_turns: int = 50
    ) -> Dict[str, Any]:
        """
        Get full chat history

        Args:
            chat_id: Chat session ID
            db: Database session
            max_turns: Maximum number of turns to return

        Returns:
            Chat history with metadata
        """
        try:
            # Get session
            session = self.conversation_manager.get_session(chat_id, db)

            if not session:
                raise ValueError(f"Chat session {chat_id} not found")

            # Get history
            history = self.conversation_manager.get_conversation_history(
                chat_id=chat_id,
                db=db,
                max_turns=max_turns
            )

            return {
                "chat_id": chat_id,
                "total_messages": len(history),
                "messages": history
            }

        except Exception as e:
            logger.error(f"Error getting chat history: {str(e)}", exc_info=True)
            raise

    def reset_chat_session(
        self,
        chat_id: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Reset chat session (clear history)

        Args:
            chat_id: Chat session ID
            db: Database session

        Returns:
            Reset confirmation
        """
        try:
            # Get session
            session = self.conversation_manager.get_session(chat_id, db)

            if not session:
                raise ValueError(f"Chat session {chat_id} not found")

            # Delete all messages for this chat
            from app.db.models import ChatHistory
            db.query(ChatHistory).filter(ChatHistory.chat_id == chat_id).delete()

            # Reset session metadata
            session.total_messages = 0
            session.last_message_at = datetime.utcnow()
            session.confusion_trend = None
            session.topics_covered = None

            db.commit()

            logger.info(f"Reset chat session {chat_id}")

            return {
                "chat_id": chat_id,
                "status": "reset",
                "message": "Conversation history cleared"
            }

        except Exception as e:
            logger.error(f"Error resetting chat session: {str(e)}", exc_info=True)
            db.rollback()
            raise
