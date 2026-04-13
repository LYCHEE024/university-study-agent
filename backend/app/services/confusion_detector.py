"""
Confusion Detector Service - Analyze user questions to detect confusion level

This service uses multiple methods to detect student confusion:
1. Rule-based pattern matching for confusion indicators
2. LLM-based semantic analysis of question quality
3. History-based detection of repeated confusion

Confusion Levels:
- HIGH: "I don't understand", "What does this mean?", vague questions
- MEDIUM: "How does X relate to Y?", "Why is this important?"
- LOW: "Is it correct that...?", specific well-formed questions
"""

import logging
import re
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class ConfusionDetector:
    """Service for detecting student confusion level"""

    def __init__(self, llm_service=None):
        """
        Initialize confusion detector

        Args:
            llm_service: Optional LLM service for semantic analysis
        """
        self.llm_service = llm_service
        logger.info("ConfusionDetector initialized")

        # Define confusion indicators
        self.high_confusion_patterns = [
            r"i don'?t understand",
            r"what does (this|that|it) mean",
            r"i'?m (confused|lost)",
            r"can you explain",
            r"what is (this|that|it)",
            r"help me understand",
            r"i have no idea",
            r"completely lost",
            r"不懂",
            r"不理解",
            r"什么意思",
            r"看不懂",
            r"完全不明白"
        ]

        self.medium_confusion_patterns = [
            r"how does .+ relate to",
            r"why is .+ important",
            r"what'?s the difference between",
            r"how do (i|you|we) calculate",
            r"can you clarify",
            r"what'?s the relationship",
            r"为什么",
            r"怎么理解",
            r"有什么区别",
            r"如何计算"
        ]

        self.low_confusion_patterns = [
            r"is it correct that",
            r"am i right (that|in thinking)",
            r"so .+ means",
            r"does this mean",
            r"if i understand correctly",
            r"just to confirm",
            r"是不是",
            r"对吗",
            r"我理解的对吗"
        ]

    def detect_confusion(
        self,
        question: str,
        highlighted_text: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        use_llm: bool = False
    ) -> Dict[str, Any]:
        """
        Detect confusion level from user question

        Args:
            question: User's question
            highlighted_text: Optional highlighted text
            conversation_history: Optional conversation history
            use_llm: Whether to use LLM for semantic analysis

        Returns:
            Dictionary with:
            - confusion_level: "low", "medium", or "high"
            - indicators: List of detected indicators
            - confidence: Confidence score (0-1)
            - reasoning: Explanation of detection
        """
        try:
            # Method 1: Rule-based detection
            rule_based_result = self._rule_based_detection(question)

            # Method 2: Question quality analysis
            quality_result = self._analyze_question_quality(question, highlighted_text)

            # Method 3: History-based detection (if available)
            history_result = None
            if conversation_history:
                history_result = self._history_based_detection(question, conversation_history)

            # Method 4: LLM-based semantic analysis (if enabled and available)
            llm_result = None
            if use_llm and self.llm_service:
                llm_result = self._llm_based_detection(question, highlighted_text)

            # Combine results
            final_result = self._combine_results(
                rule_based_result,
                quality_result,
                history_result,
                llm_result
            )

            logger.info(f"Detected confusion level: {final_result['confusion_level']} (confidence: {final_result['confidence']:.2f})")
            return final_result

        except Exception as e:
            logger.error(f"Error detecting confusion: {str(e)}")
            # Default to medium confusion on error
            return {
                "confusion_level": "medium",
                "indicators": ["error_fallback"],
                "confidence": 0.5,
                "reasoning": "Error during detection, defaulting to medium confusion"
            }

    def _rule_based_detection(self, question: str) -> Dict[str, Any]:
        """
        Rule-based pattern matching for confusion indicators

        Args:
            question: User's question

        Returns:
            Detection result
        """
        question_lower = question.lower()
        indicators = []

        # Check for high confusion patterns
        for pattern in self.high_confusion_patterns:
            if re.search(pattern, question_lower):
                indicators.append(f"high_pattern: {pattern}")

        if indicators:
            return {
                "confusion_level": "high",
                "indicators": indicators,
                "confidence": 0.9,
                "reasoning": "Question contains explicit confusion indicators"
            }

        # Check for medium confusion patterns
        for pattern in self.medium_confusion_patterns:
            if re.search(pattern, question_lower):
                indicators.append(f"medium_pattern: {pattern}")

        if indicators:
            return {
                "confusion_level": "medium",
                "indicators": indicators,
                "confidence": 0.8,
                "reasoning": "Question seeks clarification or deeper understanding"
            }

        # Check for low confusion patterns
        for pattern in self.low_confusion_patterns:
            if re.search(pattern, question_lower):
                indicators.append(f"low_pattern: {pattern}")

        if indicators:
            return {
                "confusion_level": "low",
                "indicators": indicators,
                "confidence": 0.85,
                "reasoning": "Question shows understanding and seeks confirmation"
            }

        # No patterns matched - analyze question quality
        return {
            "confusion_level": "medium",
            "indicators": ["no_pattern_match"],
            "confidence": 0.6,
            "reasoning": "No specific patterns detected, defaulting to medium"
        }

    def _analyze_question_quality(
        self,
        question: str,
        highlighted_text: Optional[str]
    ) -> Dict[str, Any]:
        """
        Analyze question quality to infer confusion level

        Args:
            question: User's question
            highlighted_text: Optional highlighted text

        Returns:
            Detection result
        """
        indicators = []
        score = 0  # Higher score = lower confusion

        # Check question length
        word_count = len(question.split())
        if word_count < 5:
            indicators.append("very_short_question")
            score -= 2
        elif word_count < 10:
            indicators.append("short_question")
            score -= 1
        elif word_count > 20:
            indicators.append("detailed_question")
            score += 1

        # Check for question marks
        if "?" not in question:
            indicators.append("no_question_mark")
            score -= 1

        # Check for specific terms (indicates understanding)
        specific_terms = ["calculate", "formula", "equation", "example", "case", "figure", "table"]
        if any(term in question.lower() for term in specific_terms):
            indicators.append("specific_terminology")
            score += 2

        # Check if highlighted text is provided (shows engagement)
        if highlighted_text and len(highlighted_text) > 10:
            indicators.append("has_highlighted_text")
            score += 1

        # Check for vague language
        vague_terms = ["this", "that", "it", "thing", "stuff"]
        vague_count = sum(1 for term in vague_terms if term in question.lower().split())
        if vague_count >= 2:
            indicators.append("vague_language")
            score -= 2

        # Determine confusion level based on score
        if score >= 2:
            confusion_level = "low"
            confidence = 0.75
            reasoning = "Question is specific and well-formed"
        elif score <= -2:
            confusion_level = "high"
            confidence = 0.75
            reasoning = "Question is vague or poorly formed"
        else:
            confusion_level = "medium"
            confidence = 0.65
            reasoning = "Question quality is moderate"

        return {
            "confusion_level": confusion_level,
            "indicators": indicators,
            "confidence": confidence,
            "reasoning": reasoning
        }

    def _history_based_detection(
        self,
        question: str,
        conversation_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Detect repeated confusion from conversation history

        Args:
            question: Current question
            conversation_history: Previous conversation

        Returns:
            Detection result
        """
        if not conversation_history:
            return {
                "confusion_level": "medium",
                "indicators": ["no_history"],
                "confidence": 0.5,
                "reasoning": "No conversation history available"
            }

        indicators = []

        # Extract keywords from current question
        keywords = self._extract_keywords(question)

        # Check for repeated topics with high confusion
        repeated_high_confusion = 0
        for turn in conversation_history[-5:]:  # Check last 5 turns
            if turn.get("confusion_level") == "high":
                turn_keywords = self._extract_keywords(turn.get("question", ""))
                if any(kw in turn_keywords for kw in keywords):
                    repeated_high_confusion += 1
                    indicators.append("repeated_high_confusion")

        # Check confusion trend
        recent_confusion_levels = [
            turn.get("confusion_level")
            for turn in conversation_history[-3:]
            if turn.get("confusion_level")
        ]

        if repeated_high_confusion >= 2:
            return {
                "confusion_level": "high",
                "indicators": indicators,
                "confidence": 0.85,
                "reasoning": "Student repeatedly confused on this topic"
            }

        # Analyze trend
        if recent_confusion_levels:
            level_map = {"low": 1, "medium": 2, "high": 3}
            avg_confusion = sum(level_map.get(level, 2) for level in recent_confusion_levels) / len(recent_confusion_levels)

            if avg_confusion >= 2.5:
                indicators.append("declining_trend")
                return {
                    "confusion_level": "high",
                    "indicators": indicators,
                    "confidence": 0.75,
                    "reasoning": "Confusion level is increasing"
                }
            elif avg_confusion <= 1.5:
                indicators.append("improving_trend")
                return {
                    "confusion_level": "low",
                    "indicators": indicators,
                    "confidence": 0.75,
                    "reasoning": "Student understanding is improving"
                }

        return {
            "confusion_level": "medium",
            "indicators": indicators,
            "confidence": 0.6,
            "reasoning": "No clear pattern in conversation history"
        }

    def _llm_based_detection(
        self,
        question: str,
        highlighted_text: Optional[str]
    ) -> Dict[str, Any]:
        """
        Use LLM to semantically analyze question quality

        Args:
            question: User's question
            highlighted_text: Optional highlighted text

        Returns:
            Detection result
        """
        if not self.llm_service:
            return None

        try:
            prompt = f"""Analyze this student question and determine their confusion level.

Question: "{question}"
{f'Highlighted text: "{highlighted_text}"' if highlighted_text else ''}

Confusion levels:
- HIGH: Student doesn't understand the concept, question is vague or shows fundamental confusion
- MEDIUM: Student has partial understanding, seeks clarification or deeper insight
- LOW: Student understands well, seeks confirmation or minor clarification

Respond with ONLY one word: HIGH, MEDIUM, or LOW"""

            response = self.llm_service.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=10
            )

            result = response.strip().upper()

            if result in ["HIGH", "MEDIUM", "LOW"]:
                return {
                    "confusion_level": result.lower(),
                    "indicators": ["llm_analysis"],
                    "confidence": 0.8,
                    "reasoning": "LLM semantic analysis"
                }

        except Exception as e:
            logger.error(f"Error in LLM-based detection: {str(e)}")

        return None

    def _combine_results(
        self,
        rule_based: Dict[str, Any],
        quality: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        llm: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Combine results from multiple detection methods

        Args:
            rule_based: Rule-based detection result
            quality: Question quality analysis result
            history: History-based detection result
            llm: LLM-based detection result

        Returns:
            Combined detection result
        """
        # Collect all results
        results = [rule_based, quality]
        if history:
            results.append(history)
        if llm:
            results.append(llm)

        # Weight by confidence
        level_map = {"low": 1, "medium": 2, "high": 3}
        weighted_sum = 0
        total_confidence = 0

        for result in results:
            level_value = level_map[result["confusion_level"]]
            confidence = result["confidence"]
            weighted_sum += level_value * confidence
            total_confidence += confidence

        # Calculate weighted average
        avg_level = weighted_sum / total_confidence if total_confidence > 0 else 2

        # Map back to confusion level
        if avg_level <= 1.5:
            final_level = "low"
        elif avg_level >= 2.5:
            final_level = "high"
        else:
            final_level = "medium"

        # Combine indicators
        all_indicators = []
        for result in results:
            all_indicators.extend(result["indicators"])

        # Combine reasoning
        reasoning_parts = [f"{r['confusion_level']} ({r['confidence']:.2f}): {r['reasoning']}" for r in results]
        combined_reasoning = " | ".join(reasoning_parts)

        return {
            "confusion_level": final_level,
            "indicators": all_indicators,
            "confidence": total_confidence / len(results),
            "reasoning": combined_reasoning
        }

    def _extract_keywords(self, text: str) -> List[str]:
        """
        Extract keywords from text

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

        return keywords
