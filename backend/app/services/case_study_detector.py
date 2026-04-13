"""
Case Study Detector Service - Detects multi-page case studies in presentations

This service analyzes PDF/PPT content to identify pages that belong to the same
case study, example, or connected narrative. This ensures the LLM sees the complete
context when generating explanations.
"""

import logging
from typing import List, Tuple, Dict, Optional
import re

from app.config.subject_config import SubjectConfig, SubjectType, FINANCE_CONFIG

logger = logging.getLogger(__name__)


class CaseStudyDetector:
    """Detects multi-page case studies using pattern-based heuristics"""

    def __init__(self, subject_config: Optional[SubjectConfig] = None):
        """Initialize detector with case study markers"""
        self.subject_config = subject_config or FINANCE_CONFIG  # Default to finance for backward compatibility

        self.case_study_markers = [
            # General markers
            'case study', 'case:', 'example:', 'problem:', 'solution:',
            'illustration:', 'worked example', 'practice problem',

            # Continuation markers
            'part 1', 'part 2', 'part 3', 'part i', 'part ii', 'part iii',
            'continued', '(cont.)', '(continued)', 'continuation',

            # Step markers
            'step 1', 'step 2', 'step 3', 'step 4', 'step 5',

            # Question/Answer patterns
            'question:', 'answer:', 'solution:', 'approach:',
            'given:', 'find:', 'required:', 'calculate:'
        ]

        # Use subject-specific number indicators instead of hardcoded currency symbols
        self.calculation_indicators = self.subject_config.number_indicators

    def detect_groups(self, processed_data: Dict) -> List[Tuple[int, int, str]]:
        """
        Detect case study groups across pages

        Args:
            processed_data: Processed PDF/PPT data with pages and content_blocks

        Returns:
            List of (start_page, end_page, title) tuples
            Example: [(25, 43, "Sour Cactus Project Analysis"), (55, 60, "Widget Corp Example")]
        """
        pages = processed_data.get('pages', [])
        if not pages:
            return []

        groups = []
        current_group_start = None
        current_group_pages = []
        current_group_title = None

        for i, page in enumerate(pages):
            page_num = page['page_number']

            # Extract page text and metadata
            text = self._extract_page_text(page)
            title = self._extract_page_title(page, text)

            # Check if this page is part of a case study
            is_case_study_marker = self._has_case_study_marker(text)
            has_calculations = self._has_calculations(text)

            # Check continuation from previous page
            is_continuation = False
            if i > 0 and current_group_pages:
                prev_page = pages[i - 1]
                prev_text = self._extract_page_text(prev_page)
                prev_title = self._extract_page_title(prev_page, prev_text)

                # Same title or similar content = continuation
                is_continuation = (
                    self._titles_match(title, prev_title) or
                    self._has_continuation_marker(text) or
                    (has_calculations and self._has_calculations(prev_text))
                )

            # Decide: start new group, continue group, or end group
            if is_case_study_marker or (is_continuation and current_group_pages):
                # Part of a case study
                if current_group_start is None:
                    # Start new group
                    current_group_start = page_num
                    current_group_title = self._extract_case_study_title(text, title)

                current_group_pages.append(page_num)

            else:
                # Not part of case study - save previous group if exists
                if current_group_start and len(current_group_pages) >= 2:
                    # Only save multi-page groups
                    groups.append((
                        current_group_start,
                        current_group_pages[-1],
                        current_group_title or f"Case Study (Pages {current_group_start}-{current_group_pages[-1]})"
                    ))

                # Reset
                current_group_start = None
                current_group_pages = []
                current_group_title = None

        # Don't forget last group
        if current_group_start and len(current_group_pages) >= 2:
            groups.append((
                current_group_start,
                current_group_pages[-1],
                current_group_title or f"Case Study (Pages {current_group_start}-{current_group_pages[-1]})"
            ))

        logger.info(f"Detected {len(groups)} case study groups: {groups}")
        return groups

    def _extract_page_text(self, page: Dict) -> str:
        """Extract all text from page"""
        blocks = page.get('content_blocks', [])
        text_parts = []
        for block in blocks:
            if block['type'] == 'paragraph':
                text_parts.append(block['text'])
        return ' '.join(text_parts)

    def _extract_page_title(self, page: Dict, text: str) -> str:
        """Extract page title from content"""
        # Try to get first substantial text block as title
        blocks = page.get('content_blocks', [])
        for block in blocks:
            if block['type'] == 'paragraph':
                title = block['text'].strip()
                if len(title) > 5 and len(title) < 150:
                    return title

        # Fallback: use first 100 chars
        return text[:100].strip() if text else ""

    def _has_case_study_marker(self, text: str) -> bool:
        """Check if text contains case study markers"""
        text_lower = text.lower()
        return any(marker in text_lower for marker in self.case_study_markers)

    def _has_calculations(self, text: str) -> bool:
        """Check if text contains calculations/formulas"""
        # Need both currency/numbers AND operators
        has_currency_or_numbers = any(indicator in text for indicator in ['$', '€', '£', '¥']) or bool(re.search(r'\d{1,3}[,\d]*', text))
        has_operators = any(op in text for op in ['+', '−', '×', '÷', '=', '*', '/'])
        return has_currency_or_numbers and has_operators

    def _titles_match(self, title1: str, title2: str) -> bool:
        """Check if two titles are similar (indicate same case study)"""
        if not title1 or not title2:
            return False

        # Simple word overlap similarity
        words1 = set(title1.lower().split())
        words2 = set(title2.lower().split())

        # Remove common stopwords
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for'}
        words1 = words1 - stopwords
        words2 = words2 - stopwords

        if not words1 or not words2:
            return False

        # Calculate overlap
        overlap = len(words1 & words2)
        union = len(words1 | words2)
        similarity = overlap / union if union > 0 else 0

        return similarity > 0.5  # 50% word overlap

    def _has_continuation_marker(self, text: str) -> bool:
        """Check if text explicitly indicates continuation"""
        continuation_patterns = [
            'continued', '(cont.)', '(continued)', 'continuation',
            'part 2', 'part 3', 'part ii', 'part iii',
            'next', 'following'
        ]
        text_lower = text.lower()
        return any(pattern in text_lower for pattern in continuation_patterns)

    def _extract_case_study_title(self, text: str, fallback_title: str) -> str:
        """Extract meaningful case study title"""
        # Try to find case study name
        patterns = [
            r'case study[:\s]+([^\n.]+)',
            r'example[:\s]+([^\n.]+)',
            r'problem[:\s]+([^\n.]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
                if len(title) > 5 and len(title) < 100:
                    return title

        # Fallback to page title
        return fallback_title[:80] if fallback_title else "Unnamed Case Study"

    def find_case_study_for_page(self, page_num: int, groups: List[Tuple[int, int, str]]) -> Optional[Tuple[int, int, str]]:
        """
        Find which case study group a page belongs to

        Args:
            page_num: Page number to check
            groups: List of (start, end, title) tuples

        Returns:
            (start, end, title) if page is in a case study, None otherwise
        """
        for start, end, title in groups:
            if start <= page_num <= end:
                return (start, end, title)
        return None
