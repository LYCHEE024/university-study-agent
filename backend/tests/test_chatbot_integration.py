"""
Integration tests for chatbot functionality
"""

import pytest
import asyncio
from sqlalchemy.orm import Session

from app.services.chat_service import ChatService
from app.services.confusion_detector import ConfusionDetector
from app.services.teaching_style_adapter import TeachingStyleAdapter
from app.db.base import SessionLocal


class TestChatbotIntegration:
    """Integration tests for complete chatbot flow"""

    @pytest.fixture
    def db(self):
        """Database session fixture"""
        db = SessionLocal()
        yield db
        db.close()

    @pytest.fixture
    def chat_service(self):
        """Chat service fixture"""
        return ChatService()

    @pytest.mark.asyncio
    async def test_full_conversation_flow(self, chat_service, db):
        """Test complete conversation flow from question to response"""
        # Test parameters
        upload_id = "1a26fb60-1b4e-4565-b36c-013954777b5f"
        doc_id = "bilingual-comp-1a26fb60"

        # Create chat session
        session = chat_service.create_chat_session(
            upload_id=upload_id,
            doc_id=doc_id,
            student_id=None,
            db=db
        )

        assert session["chat_id"] is not None
        assert session["total_messages"] == 0

        chat_id = session["chat_id"]

        # Send first message (high confusion)
        response1 = await chat_service.process_message(
            chat_id=chat_id,
            upload_id=upload_id,
            doc_id=doc_id,
            message="I don't understand what erosion effect means",
            highlighted_text="侵蚀效应 (Erosion Effect)",
            page_number=33,
            context={},
            db=db
        )

        assert response1["teaching_style"] == "direct"
        assert response1["confusion_level"] == "high"
        assert len(response1["response"]) > 0
        assert len(response1["follow_up_suggestions"]) > 0

        # Send second message (low confusion)
        response2 = await chat_service.process_message(
            chat_id=chat_id,
            upload_id=upload_id,
            doc_id=doc_id,
            message="Is it correct that erosion effect reduces the NPV of a new project?",
            highlighted_text=None,
            page_number=33,
            context={},
            db=db
        )

        # Should use socratic or hybrid style for low confusion
        assert response2["teaching_style"] in ["socratic", "hybrid"]
        assert len(response2["response"]) > 0

        # Get conversation history
        history = chat_service.get_chat_history(chat_id, db, max_turns=10)

        assert history["total_messages"] == 2
        assert len(history["messages"]) == 2

        # Reset chat
        reset_result = chat_service.reset_chat_session(chat_id, db)

        assert reset_result["status"] == "reset"

        # Verify history is cleared
        history_after_reset = chat_service.get_chat_history(chat_id, db, max_turns=10)
        assert history_after_reset["total_messages"] == 0


class TestConfusionDetection:
    """Tests for confusion detection"""

    @pytest.fixture
    def detector(self):
        """Confusion detector fixture"""
        return ConfusionDetector()

    def test_high_confusion_detection(self, detector):
        """Test detection of high confusion"""
        questions = [
            "I don't understand this at all",
            "What does this mean?",
            "I'm completely lost",
            "不懂",
            "什么意思"
        ]

        for question in questions:
            result = detector.detect_confusion(question)
            assert result["confusion_level"] == "high"
            assert result["confidence"] > 0.7

    def test_medium_confusion_detection(self, detector):
        """Test detection of medium confusion"""
        questions = [
            "How does NPV relate to IRR?",
            "Why is this important?",
            "What's the difference between erosion and cannibalization?",
            "为什么",
            "怎么理解"
        ]

        for question in questions:
            result = detector.detect_confusion(question)
            # Medium or high is acceptable for these questions
            assert result["confusion_level"] in ["medium", "high"]

    def test_low_confusion_detection(self, detector):
        """Test detection of low confusion"""
        questions = [
            "Is it correct that NPV = PV(inflows) - PV(outflows)?",
            "Am I right in thinking that higher discount rate means lower NPV?",
            "So erosion effect means the new product reduces sales of existing products?",
            "对吗",
            "我理解的对吗"
        ]

        for question in questions:
            result = detector.detect_confusion(question)
            # Low or medium is acceptable
            assert result["confusion_level"] in ["low", "medium"]


class TestTeachingStyleAdapter:
    """Tests for teaching style adaptation"""

    @pytest.fixture
    def adapter(self):
        """Teaching style adapter fixture"""
        return TeachingStyleAdapter()

    def test_style_selection_for_high_confusion(self, adapter):
        """Test that high confusion leads to direct teaching"""
        style = adapter.select_teaching_style(
            confusion_level="high",
            conversation_history=None,
            repeated_confusion=False
        )

        assert style == "direct"

    def test_style_selection_for_low_confusion(self, adapter):
        """Test that low confusion leads to socratic teaching"""
        style = adapter.select_teaching_style(
            confusion_level="low",
            conversation_history=None,
            repeated_confusion=False
        )

        assert style == "socratic"

    def test_style_selection_for_repeated_confusion(self, adapter):
        """Test that repeated confusion always leads to direct teaching"""
        style = adapter.select_teaching_style(
            confusion_level="low",  # Even with low confusion
            conversation_history=None,
            repeated_confusion=True  # Repeated confusion
        )

        assert style == "direct"

    def test_prompt_building(self, adapter):
        """Test that prompts are built correctly"""
        context = "Test context about NPV"
        question = "What is NPV?"

        # Test direct prompt
        direct_prompt = adapter.build_teaching_prompt(
            teaching_style="direct",
            context=context,
            question=question,
            conversation_history=None
        )

        assert "clear" in direct_prompt.lower()
        assert "step-by-step" in direct_prompt.lower()
        assert context in direct_prompt
        assert question in direct_prompt

        # Test socratic prompt
        socratic_prompt = adapter.build_teaching_prompt(
            teaching_style="socratic",
            context=context,
            question=question,
            conversation_history=None
        )

        assert "question" in socratic_prompt.lower()
        assert "guide" in socratic_prompt.lower()
        assert context in socratic_prompt
        assert question in socratic_prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
