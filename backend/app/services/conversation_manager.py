"""
Conversation Manager Service - Manage conversation state and history

This service handles:
- Loading conversation history from database
- Saving new messages to database
- Formatting history for LLM context
- Detecting repeated confusion on same topics
- Managing chat session metadata
"""

import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
import json

from app.db.models import ChatHistory, ChatSession

logger = logging.getLogger(__name__)


class ConversationManager:
    """Service for managing conversation state and history"""

    def __init__(self):
        """Initialize conversation manager"""
        logger.info("ConversationManager initialized")

    def get_conversation_history(
        self,
        chat_id: str,
        db: Session,
        max_turns: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Load recent conversation history

        Args:
            chat_id: Chat session ID
            db: Database session
            max_turns: Maximum number of Q&A pairs to return

        Returns:
            List of conversation turns with question, answer, and metadata
        """
        try:
            # Query recent messages
            messages = db.query(ChatHistory).filter(
                ChatHistory.chat_id == chat_id
            ).order_by(
                desc(ChatHistory.timestamp)
            ).limit(max_turns).all()

            # Reverse to get chronological order
            messages = list(reversed(messages))

            # Format messages
            history = []
            for msg in messages:
                history.append({
                    "question": msg.question,
                    "answer": msg.answer,
                    "teaching_style": msg.teaching_style,
                    "confusion_level": msg.confusion_level,
                    "page_number": msg.page_number,
                    "timestamp": msg.timestamp.isoformat() if msg.timestamp else None
                })

            logger.info(f"Loaded {len(history)} messages for chat {chat_id}")
            return history

        except Exception as e:
            logger.error(f"Error loading conversation history: {str(e)}")
            return []

    def save_message(
        self,
        chat_id: str,
        upload_id: str,
        doc_id: str,
        question: str,
        answer: str,
        sources: Dict[str, Any],
        teaching_style: str,
        confusion_level: str,
        context_used: Dict[str, Any],
        follow_up_suggestions: List[str],
        confidence: float,
        page_number: Optional[int],
        highlighted_text: Optional[str],
        db: Session
    ) -> str:
        """
        Save Q&A pair to database

        Args:
            chat_id: Chat session ID
            upload_id: Upload ID
            doc_id: Document ID
            question: User's question
            answer: Chatbot's answer
            sources: Source information
            teaching_style: Teaching style used
            confusion_level: Detected confusion level
            context_used: Full context object
            follow_up_suggestions: Suggested follow-up questions
            confidence: Response confidence (0-1)
            page_number: Page number context
            highlighted_text: User's highlighted text
            db: Database session

        Returns:
            Message ID
        """
        try:
            # Create message record
            message = ChatHistory(
                chat_id=chat_id,
                upload_id=upload_id,
                doc_id=doc_id,
                question=question,
                answer=answer,
                sources=json.dumps(sources),
                confidence=int(confidence * 100),  # Convert to 0-100
                teaching_style=teaching_style,
                confusion_level=confusion_level,
                context_used=context_used,
                follow_up_suggestions=follow_up_suggestions,
                page_number=page_number,
                highlighted_text=highlighted_text,
                timestamp=datetime.utcnow()
            )

            db.add(message)
            db.commit()
            db.refresh(message)

            # Update session metadata
            self._update_session_metadata(
                chat_id=chat_id,
                teaching_style=teaching_style,
                confusion_level=confusion_level,
                db=db
            )

            logger.info(f"Saved message {message.id} for chat {chat_id}")
            return str(message.id)

        except Exception as e:
            logger.error(f"Error saving message: {str(e)}")
            db.rollback()
            raise

    def format_history_for_llm(
        self,
        history: List[Dict[str, Any]],
        max_turns: int = 5
    ) -> str:
        """
        Format conversation history for LLM context

        Args:
            history: List of conversation turns
            max_turns: Maximum number of turns to include

        Returns:
            Formatted history string
        """
        if not history:
            return "No previous conversation."

        # Take only the most recent turns
        recent_history = history[-max_turns:]

        formatted = "Previous conversation:\n\n"
        for i, turn in enumerate(recent_history, 1):
            formatted += f"Turn {i}:\n"
            formatted += f"Student: {turn['question']}\n"
            formatted += f"Teacher: {turn['answer']}\n\n"

        return formatted

    def detect_repeated_confusion(
        self,
        history: List[Dict[str, Any]],
        current_question: str,
        topic_keywords: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Detect if student is repeatedly confused on the same topic

        Args:
            history: Conversation history
            current_question: Current question
            topic_keywords: Optional keywords to identify topic

        Returns:
            Dictionary with:
            - is_repeated: Whether this is repeated confusion
            - previous_count: Number of previous questions on same topic
            - confusion_trend: "improving", "stable", or "declining"
        """
        if not history:
            return {
                "is_repeated": False,
                "previous_count": 0,
                "confusion_trend": "stable"
            }

        # Extract keywords from current question if not provided
        if not topic_keywords:
            topic_keywords = self._extract_keywords(current_question)

        # Count previous questions on same topic
        previous_count = 0
        confusion_levels = []

        for turn in history:
            # Check if question contains any of the topic keywords
            question_lower = turn["question"].lower()
            if any(keyword.lower() in question_lower for keyword in topic_keywords):
                previous_count += 1
                if turn.get("confusion_level"):
                    confusion_levels.append(turn["confusion_level"])

        # Determine confusion trend
        confusion_trend = "stable"
        if len(confusion_levels) >= 2:
            # Map confusion levels to numeric values
            level_map = {"low": 1, "medium": 2, "high": 3}
            numeric_levels = [level_map.get(level, 2) for level in confusion_levels]

            # Compare recent vs earlier
            recent_avg = sum(numeric_levels[-2:]) / 2
            earlier_avg = sum(numeric_levels[:-2]) / len(numeric_levels[:-2]) if len(numeric_levels) > 2 else recent_avg

            if recent_avg < earlier_avg:
                confusion_trend = "improving"
            elif recent_avg > earlier_avg:
                confusion_trend = "declining"

        return {
            "is_repeated": previous_count > 0,
            "previous_count": previous_count,
            "confusion_trend": confusion_trend
        }

    def create_session(
        self,
        chat_id: str,
        upload_id: str,
        doc_id: str,
        student_id: Optional[str],
        user_id: Optional[int],
        db: Session
    ) -> ChatSession:
        """
        Create a new chat session

        Args:
            chat_id: Chat session ID
            upload_id: Upload ID
            doc_id: Document ID
            student_id: Optional student ID
            user_id: Optional user ID (for authentication)
            db: Database session

        Returns:
            Created ChatSession object
        """
        try:
            session = ChatSession(
                chat_id=chat_id,
                upload_id=upload_id,
                doc_id=doc_id,
                student_id=student_id,
                user_id=user_id,
                created_at=datetime.utcnow(),
                last_message_at=datetime.utcnow(),
                total_messages=0,
                current_teaching_style="direct",
                is_active=True
            )

            db.add(session)
            db.commit()
            db.refresh(session)

            logger.info(f"Created chat session {chat_id}")
            return session

        except Exception as e:
            logger.error(f"Error creating session: {str(e)}")
            db.rollback()
            raise

    def get_session(
        self,
        chat_id: str,
        db: Session
    ) -> Optional[ChatSession]:
        """
        Get chat session by ID

        Args:
            chat_id: Chat session ID
            db: Database session

        Returns:
            ChatSession object or None
        """
        try:
            session = db.query(ChatSession).filter(
                ChatSession.chat_id == chat_id
            ).first()

            return session

        except Exception as e:
            logger.error(f"Error getting session: {str(e)}")
            return None

    def _update_session_metadata(
        self,
        chat_id: str,
        teaching_style: str,
        confusion_level: str,
        db: Session
    ):
        """
        Update session metadata after new message

        Args:
            chat_id: Chat session ID
            teaching_style: Teaching style used
            confusion_level: Detected confusion level
            db: Database session
        """
        try:
            session = db.query(ChatSession).filter(
                ChatSession.chat_id == chat_id
            ).first()

            if session:
                session.last_message_at = datetime.utcnow()
                session.total_messages += 1
                session.current_teaching_style = teaching_style

                # Update confusion trend
                history = self.get_conversation_history(chat_id, db, max_turns=5)
                if len(history) >= 2:
                    recent_confusion = [h.get("confusion_level") for h in history[-3:] if h.get("confusion_level")]
                    if recent_confusion:
                        level_map = {"low": 1, "medium": 2, "high": 3}
                        avg_confusion = sum(level_map.get(level, 2) for level in recent_confusion) / len(recent_confusion)

                        if avg_confusion < 1.5:
                            session.confusion_trend = "improving"
                        elif avg_confusion > 2.5:
                            session.confusion_trend = "declining"
                        else:
                            session.confusion_trend = "stable"

                db.commit()

        except Exception as e:
            logger.error(f"Error updating session metadata: {str(e)}")
            db.rollback()

    def _extract_keywords(self, text: str) -> List[str]:
        """
        Extract keywords from text (simple implementation)

        Args:
            text: Input text

        Returns:
            List of keywords
        """
        # Remove common words
        stop_words = {
            "what", "is", "the", "a", "an", "how", "why", "when", "where",
            "does", "do", "can", "could", "would", "should", "this", "that",
            "these", "those", "i", "you", "we", "they", "it", "mean", "means"
        }

        # Split and filter
        words = text.lower().split()
        keywords = [w.strip("?.,!") for w in words if w.lower() not in stop_words and len(w) > 3]

        return keywords[:5]  # Return top 5 keywords
