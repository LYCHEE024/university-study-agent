"""
Quality Validator - Post-generation quality checks

Validates generated content for 6 major quality issues:
1. Professor impersonation ("我是Hardy Hulley")
2. Forward-referencing future pages
3. Uncertain tone ("可能是", "也许")
4. Skipped table rows
5. Inaccurate analogies
6. AI formatting markers

This validator catches issues that prompt engineering alone cannot prevent.
"""

from typing import Dict, List, Any, Optional
import re
import logging

from app.validators import BaseValidator, ValidationResult
from app.config.subject_config import SubjectConfig

logger = logging.getLogger(__name__)


class QualityValidator(BaseValidator):
    """
    Validates generated content quality

    Purpose: Catch all 6 major quality issues that have occurred in past generations
    """

    def __init__(self, subject_config: Optional[SubjectConfig] = None):
        super().__init__(name="QualityValidator")
        self.subject_config = subject_config

    def validate(self, data: Dict[str, Any]) -> ValidationResult:
        """
        Validate generated page content

        Args:
            data: Dictionary containing:
                - page: Generated page dict with 'content', 'page_number', etc.
                - current_page_number: Current page number being validated
                - source_page: Optional source page data for table checking
                - cluster_pages: Optional list of page numbers in the same semantic cluster

        Returns:
            ValidationResult with any errors/warnings found
        """
        result = self._create_result(passed=True)

        page = data.get('page')
        current_page_number = data.get('current_page_number')
        source_page = data.get('source_page')
        cluster_pages = data.get('cluster_pages')  # NEW: Get cluster information

        if not page:
            result.add_error(
                issue_type='missing_data',
                message='Missing page data in validation input',
                suggestion='Ensure page dict is provided'
            )
            return result

        content = page.get('content', '')

        if not content:
            result.add_warning(
                issue_type='empty_content',
                message=f'Page {current_page_number} has no content',
                suggestion='Check if page generation succeeded'
            )
            return result

        # Run all 6 quality checks
        self.check_professor_impersonation(content, result)
        self.check_forward_referencing(content, current_page_number, result, cluster_pages)  # Pass cluster info
        self.check_uncertain_tone(content, result)
        self.check_table_completeness(content, source_page, result)
        self.check_analogy_quality(content, result)
        self.check_ai_markers(content, result)

        logger.info(f"Quality validation for page {current_page_number}: {result}")
        return result

    def check_professor_impersonation(self, content: str, result: ValidationResult):
        """
        Check for professor impersonation phrases

        Forbidden phrases:
        - "我是Hardy Hulley", "我是教授", "欢迎来到我的课堂"
        - "I am Hardy Hulley", "I am the professor", "Welcome to my class"
        - Any phrases from subject_config.forbidden_phrases
        """
        # Default forbidden phrases
        forbidden_patterns = [
            r'我是.*?(Hardy|Hulley|教授|Professor)',
            r'I am.*?(Hardy|Hulley|Professor|the professor)',
            r'欢迎来到.*?课堂',
            r'Welcome to.*?(my class|this class|the class)'
        ]

        # Add subject-specific forbidden phrases
        if self.subject_config:
            for phrase in self.subject_config.forbidden_phrases:
                # Escape special regex characters
                escaped = re.escape(phrase)
                forbidden_patterns.append(escaped)

        for pattern in forbidden_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Extract context (50 chars before and after)
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]

                result.add_error(
                    issue_type='professor_impersonation',
                    message=f'Professor impersonation detected: "{match.group()}"',
                    context=context,
                    suggestion='Remove first-person professor language. Write in third-person educational style.'
                )

    def check_forward_referencing(self, content: str, current_page_number: int,
                                  result: ValidationResult, cluster_pages: Optional[List[int]] = None):
        """
        Check for forward-referencing future pages

        Rules:
        - When explaining page N, only reference page N and earlier pages
        - EXCEPTION: Pages in the same semantic cluster can reference each other
          (e.g., multi-page case studies, connected tables)
        - Never reference page N+1 or later outside the cluster

        Args:
            cluster_pages: Optional list of page numbers in the same cluster as current page
                          If provided, forward-references within cluster are allowed

        Patterns to detect:
        - "第X页" (Chinese)
        - "page X" (English)
        - "见第X页", "参考第X页"
        - "see page X", "refer to page X"
        """
        if not current_page_number:
            return

        # DEBUG: Log cluster information
        logger.info(f"[CLUSTER-DEBUG] Page {current_page_number}: cluster_pages = {cluster_pages}")

        # Pattern 1: Chinese page references "第X页"
        chinese_pattern = r'第\s*(\d+)\s*页'
        matches = re.finditer(chinese_pattern, content)

        for match in matches:
            ref_page = int(match.group(1))
            if ref_page > current_page_number:
                # Check if this is a forward-reference within the same cluster
                if cluster_pages and ref_page in cluster_pages:
                    # Allowed: Forward-reference within the same semantic cluster
                    logger.info(f"[CLUSTER-DEBUG] Page {current_page_number} → Page {ref_page}: ALLOWED (same cluster)")
                    continue

                # Not in same cluster: This is a forbidden forward-reference
                # Extract context
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]

                result.add_error(
                    issue_type='forward_referencing',
                    message=f'Forward-reference detected: Page {current_page_number} references future page {ref_page}',
                    context=context,
                    location={'current_page': current_page_number, 'referenced_page': ref_page},
                    suggestion=f'Only reference page {current_page_number} and earlier pages. Remove reference to page {ref_page}.'
                )

        # Pattern 2: English page references "page X"
        english_pattern = r'page\s+(\d+)'
        matches = re.finditer(english_pattern, content, re.IGNORECASE)

        for match in matches:
            ref_page = int(match.group(1))
            if ref_page > current_page_number:
                # Check if this is a forward-reference within the same cluster
                if cluster_pages and ref_page in cluster_pages:
                    # Allowed: Forward-reference within the same semantic cluster
                    logger.info(f"[CLUSTER-DEBUG] Page {current_page_number} → Page {ref_page}: ALLOWED (same cluster)")
                    continue

                # Not in same cluster: This is a forbidden forward-reference
                # Extract context
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]

                result.add_error(
                    issue_type='forward_referencing',
                    message=f'Forward-reference detected: Page {current_page_number} references future page {ref_page}',
                    context=context,
                    location={'current_page': current_page_number, 'referenced_page': ref_page},
                    suggestion=f'Only reference page {current_page_number} and earlier pages. Remove reference to page {ref_page}.'
                )

    def check_uncertain_tone(self, content: str, result: ValidationResult):
        """
        Check for uncertain tone and assumption language

        Forbidden phrases:
        - Chinese: "可能是", "也许", "要么是", "或者是", "它可能代表", "这可能是"
        - English: "might be", "could be", "possibly", "perhaps", "it might represent"

        These phrases indicate the LLM is guessing rather than explaining definitively.
        """
        uncertain_patterns = [
            # Chinese uncertain phrases
            (r'可能是', '可能是'),
            (r'也许', '也许'),
            (r'要么是', '要么是'),
            (r'或者是', '或者是'),
            (r'它可能代表', '它可能代表'),
            (r'这可能是', '这可能是'),
            (r'可能代表', '可能代表'),
            (r'也许是', '也许是'),

            # English uncertain phrases
            (r'\bmight be\b', 'might be'),
            (r'\bcould be\b', 'could be'),
            (r'\bpossibly\b', 'possibly'),
            (r'\bperhaps\b', 'perhaps'),
            (r'\bit might represent\b', 'it might represent'),
            (r'\bthis might be\b', 'this might be'),
            (r'\bthis could be\b', 'this could be'),
        ]

        for pattern, phrase_name in uncertain_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Extract context
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]

                result.add_error(
                    issue_type='uncertain_tone',
                    message=f'Uncertain tone detected: "{match.group()}"',
                    context=context,
                    suggestion=f'Replace uncertain language with definitive explanations. Use "根据第X页" or "based on page X" to cite sources.'
                )

    def check_table_completeness(self, content: str, source_page: Optional[Dict],
                                 result: ValidationResult):
        """
        Check for skipped table rows

        Detects phrases that indicate the LLM skipped explaining some rows:
        - Chinese: "类似的计算", "其他行类似", "规律继续", "以此类推"
        - English: "similar calculation", "other rows are similar", "pattern continues"

        If source_page is provided, also checks if all table cells are mentioned.
        """
        skip_patterns = [
            # Chinese skip phrases
            (r'类似的计算', '类似的计算'),
            (r'其他行类似', '其他行类似'),
            (r'规律继续', '规律继续'),
            (r'以此类推', '以此类推'),
            (r'其余.*?类似', '其余...类似'),
            (r'剩余.*?类似', '剩余...类似'),

            # English skip phrases
            (r'\bsimilar calculation\b', 'similar calculation'),
            (r'\bother rows are similar\b', 'other rows are similar'),
            (r'\bpattern continues\b', 'pattern continues'),
            (r'\band so on\b', 'and so on'),
            (r'\betc\.?\b', 'etc.'),
        ]

        for pattern, phrase_name in skip_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Extract context
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]

                result.add_error(
                    issue_type='skipped_rows',
                    message=f'Table row skipping detected: "{match.group()}"',
                    context=context,
                    suggestion='Explain EVERY row in the table. Do not skip rows with phrases like "类似的计算" or "similar calculation".'
                )

        # If source_page provided, check table cell count
        if source_page:
            content_blocks = source_page.get('content_blocks', [])
            for block in content_blocks:
                if block.get('type') == 'table':
                    table_data = block.get('table_data', {})
                    rows = table_data.get('rows', [])
                    if rows:
                        total_cells = sum(len(row) for row in rows)
                        if total_cells > 10:  # Only check large tables
                            # This is a warning, not an error (hard to verify programmatically)
                            result.add_warning(
                                issue_type='large_table',
                                message=f'Large table detected with {total_cells} cells. Verify all cells are explained.',
                                location={'total_cells': total_cells, 'rows': len(rows)},
                                suggestion='Manually verify that all table cells are explained in the generated content.'
                            )

    def check_analogy_quality(self, content: str, result: ValidationResult):
        """
        Check for known bad analogy patterns

        Known bad patterns:
        - "投资组合.*班级.*成绩" (portfolio returns compared to class grades - confuses concepts)
        - Far-fetched analogies that don't map structurally

        This is a WARNING, not an ERROR, because analogy quality is subjective.
        Future: Could use LLM-based semantic validation.
        """
        bad_analogy_patterns = [
            # Known bad pattern from past generations
            (r'投资组合.*班级.*成绩', 'portfolio returns compared to class grades'),
            (r'班级.*成绩.*投资组合', 'class grades compared to portfolio returns'),

            # Other potentially problematic patterns
            (r'就像.*但是.*不同', 'analogy with immediate contradiction'),
        ]

        for pattern, description in bad_analogy_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Extract context
                start = max(0, match.start() - 100)
                end = min(len(content), match.end() + 100)
                context = content[start:end]

                result.add_warning(
                    issue_type='bad_analogy',
                    message=f'Potentially bad analogy detected: {description}',
                    context=context,
                    suggestion='Verify analogy has correct structure mapping. Avoid far-fetched analogies that confuse concepts.'
                )

    def check_ai_markers(self, content: str, result: ValidationResult):
        """
        Check for AI generation markers and unprofessional formatting

        Detects:
        - Excessive asterisks (>1% of text)
        - Markdown formatting artifacts
        - Other AI generation patterns

        This is a WARNING, not an ERROR, as some formatting may be intentional.
        """
        # Count asterisks
        asterisk_count = content.count('*')
        total_chars = len(content)

        if total_chars > 0:
            asterisk_percentage = (asterisk_count / total_chars) * 100

            if asterisk_percentage > 1.0:
                result.add_warning(
                    issue_type='ai_markers',
                    message=f'Excessive asterisks detected: {asterisk_count} asterisks ({asterisk_percentage:.2f}% of text)',
                    suggestion='Remove excessive markdown formatting. Use clean, professional text.'
                )

        # Check for other AI markers
        ai_marker_patterns = [
            (r'\*\*\*+', 'triple asterisks'),
            (r'```', 'code block markers'),
            (r'---+', 'horizontal rules'),
        ]

        for pattern, description in ai_marker_patterns:
            matches = re.finditer(pattern, content)
            if len(list(re.finditer(pattern, content))) > 3:  # More than 3 occurrences
                result.add_warning(
                    issue_type='ai_markers',
                    message=f'Multiple {description} detected',
                    suggestion='Remove markdown formatting artifacts. Use clean, professional text.'
                )


def validate_quality(page: Dict, current_page_number: int,
                    source_page: Optional[Dict] = None,
                    subject_config: Optional[SubjectConfig] = None,
                    cluster_pages: Optional[List[int]] = None) -> ValidationResult:
    """
    Convenience function to validate page quality

    Args:
        page: Generated page dict
        current_page_number: Current page number
        source_page: Optional source page data for table checking
        subject_config: Optional subject configuration
        cluster_pages: Optional list of page numbers in the same semantic cluster

    Returns:
        ValidationResult
    """
    validator = QualityValidator(subject_config=subject_config)
    result = validator.validate({
        'page': page,
        'current_page_number': current_page_number,
        'source_page': source_page,
        'cluster_pages': cluster_pages
    })

    return result


if __name__ == "__main__":
    print("QualityValidator module loaded successfully")
    print("Use validate_quality(page, current_page_number, source_page, subject_config) to validate pages")
