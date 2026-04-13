"""
Knowledge Extractor Service
Extracts discrete knowledge points from slides for Learning Magic generation
"""
import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class KnowledgeExtractor:
    """Extract and classify knowledge points from slides"""

    def __init__(self):
        # Patterns to detect questions
        self.question_patterns = [
            r'^\s*\d+[\.\)]\s+',           # "1. Question" or "1) Question"
            r'^\s*\(?[a-z]\)',              # "(a) Question" or "a) Question"
            r'\?$',                         # Ends with ?
            r'\bcalculate\b',               # "Calculate..."
            r'\bfind\b',                    # "Find..."
            r'\bdetermine\b',               # "Determine..."
            r'\bsolve\b',                   # "Solve..."
            r'\bwhat is\b',                 # "What is..."
            r'\bhow do\b',                  # "How do..."
            r'\bexercise\b',                # "Exercise 1"
            r'\bpractice\b',                # "Practice problem"
            r'\bquestion\b',                # "Question 1"
        ]

        # Keywords for definitions
        self.definition_keywords = [
            'definition', 'is defined as', 'refers to', 'means that',
            'is a', 'is an', 'denotes', 'represents'
        ]

        # Keywords for formulas/theorems
        self.formula_keywords = [
            'formula', 'equation', 'theorem', 'law', 'principle',
            'rule', 'relationship', 'identity'
        ]

        # Patterns for mathematical content
        self.math_patterns = [
            r'=',                           # Contains equals sign
            r'\$.*\$',                      # LaTeX math
            r'\+|\-|\*|/',                  # Math operators
            r'\d+\s*[×÷]\s*\d+',           # Multiplication/division symbols
            r'∑|∫|∂|√',                     # Math symbols
        ]

        # Keywords for examples
        self.example_keywords = [
            'example', 'instance', 'case study', 'illustration',
            'scenario', 'consider', 'suppose', 'let us'
        ]

    def extract_from_slides(
        self,
        slides: List[Dict[str, Any]],
        ppt_metadata: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Extract knowledge points from all slides

        Args:
            slides: List of slide dictionaries from ppt_processor
            ppt_metadata: Metadata about the presentation

        Returns:
            List of knowledge points with type, difficulty, content, etc.
        """
        knowledge_points = []

        logger.info(f"Extracting knowledge points from {len(slides)} slides")

        for slide_idx, slide in enumerate(slides):
            slide_number = slide_idx + 1

            # Extract from title
            if slide.get('title'):
                kp = self._create_knowledge_point(
                    slide['title'],
                    slide_number,
                    is_title=True
                )
                if kp:
                    knowledge_points.append(kp)

            # Extract from content blocks
            for block in slide.get('content', []):
                text = block.get('text', '').strip()
                if not text or len(text) < 10:  # Skip very short text
                    continue

                kp = self._create_knowledge_point(
                    text,
                    slide_number,
                    is_title=False
                )
                if kp:
                    knowledge_points.append(kp)

        # Sort by difficulty (beginner -> intermediate -> advanced)
        sorted_kps = self._sort_by_difficulty(knowledge_points)

        logger.info(f"Extracted {len(sorted_kps)} knowledge points")

        return sorted_kps

    def _create_knowledge_point(
        self,
        text: str,
        slide_number: int,
        is_title: bool = False
    ) -> Dict[str, Any]:
        """Create a knowledge point from text"""

        # Detect if it's a question
        is_question = self._is_question(text)

        # Detect type
        kp_type = self._detect_type(text, is_question)

        # Assign difficulty
        difficulty = self._assign_difficulty(text, kp_type, is_title)

        return {
            "type": kp_type,
            "difficulty": difficulty,
            "content": text,
            "slide_number": slide_number,
            "is_question": is_question,
            "is_title": is_title
        }

    def _is_question(self, text: str) -> bool:
        """Detect if text is a question"""
        text_lower = text.lower()

        # Check for question mark
        if text.strip().endswith('?'):
            return True

        # Check for question patterns
        for pattern in self.question_patterns:
            if re.search(pattern, text_lower):
                return True

        return False

    def _detect_type(self, text: str, is_question: bool) -> str:
        """Detect knowledge point type"""

        if is_question:
            return "question"

        text_lower = text.lower()

        # Check for definition
        for keyword in self.definition_keywords:
            if keyword in text_lower:
                return "definition"

        # Check for formula/theorem
        for keyword in self.formula_keywords:
            if keyword in text_lower:
                return "theorem"

        # Check for mathematical content
        for pattern in self.math_patterns:
            if re.search(pattern, text):
                return "formula"

        # Check for examples
        for keyword in self.example_keywords:
            if keyword in text_lower:
                return "example"

        # Default: explanation
        return "explanation"

    def _assign_difficulty(
        self,
        text: str,
        kp_type: str,
        is_title: bool
    ) -> str:
        """Assign difficulty level"""

        # Titles are usually beginner (overview)
        if is_title:
            return "beginner"

        # Definitions are beginner
        if kp_type == "definition":
            return "beginner"

        # Questions and examples are intermediate
        if kp_type in ["question", "example"]:
            return "intermediate"

        # Formulas and theorems can be advanced
        if kp_type in ["formula", "theorem"]:
            # Check for complexity indicators
            complexity_keywords = [
                'proof', 'derive', 'complex', 'advanced',
                'sophisticated', 'intricate'
            ]
            text_lower = text.lower()
            for keyword in complexity_keywords:
                if keyword in text_lower:
                    return "advanced"
            return "intermediate"

        # Explanations are intermediate by default
        return "intermediate"

    def _sort_by_difficulty(
        self,
        knowledge_points: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Sort knowledge points by difficulty"""

        difficulty_order = {
            "beginner": 1,
            "intermediate": 2,
            "advanced": 3
        }

        return sorted(
            knowledge_points,
            key=lambda kp: (
                difficulty_order.get(kp['difficulty'], 2),
                kp['slide_number']
            )
        )

    def extract_summary_statistics(
        self,
        knowledge_points: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract statistics about knowledge points"""

        stats = {
            "total": len(knowledge_points),
            "by_type": {},
            "by_difficulty": {},
            "questions_count": 0
        }

        for kp in knowledge_points:
            # Count by type
            kp_type = kp['type']
            stats['by_type'][kp_type] = stats['by_type'].get(kp_type, 0) + 1

            # Count by difficulty
            difficulty = kp['difficulty']
            stats['by_difficulty'][difficulty] = stats['by_difficulty'].get(difficulty, 0) + 1

            # Count questions
            if kp['is_question']:
                stats['questions_count'] += 1

        return stats
