"""
Accuracy Validator - Number and calculation validation

Validates that numbers in generated content:
1. Come from source pages (anti-hallucination)
2. Are correctly calculated
3. Have proper citations

This prevents the LLM from inventing numbers or making calculation errors.
"""

from typing import Dict, List, Any, Optional, Set
import re
import logging

from app.validators import BaseValidator, ValidationResult
from app.config.subject_config import SubjectConfig

logger = logging.getLogger(__name__)


class AccuracyValidator(BaseValidator):
    """
    Validates numerical accuracy in generated content

    Purpose: Prevent number hallucination and calculation errors
    """

    def __init__(self, subject_config: Optional[SubjectConfig] = None):
        super().__init__(name="AccuracyValidator")
        self.subject_config = subject_config

    def validate(self, data: Dict[str, Any]) -> ValidationResult:
        """
        Validate numerical accuracy

        Args:
            data: Dictionary containing:
                - page: Generated page dict with 'content'
                - current_page_number: Current page number
                - source_page: Source page data with OCR text
                - previous_pages: List of previous generated pages (for context)
                - all_source_pages: All source pages for cross-page number lookup

        Returns:
            ValidationResult with any errors/warnings found
        """
        result = self._create_result(passed=True)

        page = data.get('page')
        current_page_number = data.get('current_page_number')
        source_page = data.get('source_page')
        previous_pages = data.get('previous_pages', [])
        all_source_pages = data.get('all_source_pages', [])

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

        # Extract numbers from generated content
        generated_numbers = self._extract_numbers(content)

        if not generated_numbers:
            # No numbers to validate
            result.add_info(
                issue_type='no_numbers',
                message=f'Page {current_page_number} contains no numbers'
            )
            return result

        # Extract numbers from source pages
        source_numbers = self._extract_source_numbers(
            source_page, previous_pages, all_source_pages, current_page_number
        )

        # Validate each number
        self._validate_numbers(
            generated_numbers, source_numbers, content, current_page_number, result
        )

        logger.info(f"Accuracy validation for page {current_page_number}: {result}")
        return result

    def _extract_numbers(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract all numbers from text

        Returns list of dicts with:
        - value: The number as float
        - raw: The raw string (e.g., "$1,850,000")
        - position: Character position in text
        - context: Surrounding text
        """
        numbers = []

        # Pattern 1: Currency amounts ($1,850,000, €500, £1.5M, etc.)
        currency_pattern = r'([$€£¥])\s*([\d,]+\.?\d*)\s*([MBTKmbtk])?'
        matches = re.finditer(currency_pattern, text)
        for match in matches:
            symbol = match.group(1)
            value_str = match.group(2).replace(',', '')
            multiplier_str = match.group(3)

            try:
                value = float(value_str)

                # Apply multiplier
                if multiplier_str:
                    multiplier_map = {
                        'K': 1_000, 'k': 1_000,
                        'M': 1_000_000, 'm': 1_000_000,
                        'B': 1_000_000_000, 'b': 1_000_000_000,
                        'T': 1_000_000_000_000, 't': 1_000_000_000_000
                    }
                    value *= multiplier_map.get(multiplier_str, 1)

                # Extract context
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 30)
                context = text[start:end]

                numbers.append({
                    'value': value,
                    'raw': match.group(0),
                    'position': match.start(),
                    'context': context,
                    'type': 'currency'
                })
            except ValueError:
                pass

        # Pattern 2: Percentages (15%, 0.15, etc.)
        percentage_pattern = r'(\d+\.?\d*)\s*%'
        matches = re.finditer(percentage_pattern, text)
        for match in matches:
            try:
                value = float(match.group(1))

                # Extract context
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 30)
                context = text[start:end]

                numbers.append({
                    'value': value,
                    'raw': match.group(0),
                    'position': match.start(),
                    'context': context,
                    'type': 'percentage'
                })
            except ValueError:
                pass

        # Pattern 3: Plain numbers (1850000, 1,850,000, 1.85, etc.)
        # Only extract if >= threshold to avoid false positives (page numbers, etc.)
        threshold = self.subject_config.significant_number_threshold if self.subject_config else 10.0
        plain_pattern = r'\b([\d,]+\.?\d*)\b'
        matches = re.finditer(plain_pattern, text)
        for match in matches:
            value_str = match.group(1).replace(',', '')
            try:
                value = float(value_str)

                # Only include significant numbers
                if abs(value) >= threshold:
                    # Extract context
                    start = max(0, match.start() - 30)
                    end = min(len(text), match.end() + 30)
                    context = text[start:end]

                    numbers.append({
                        'value': value,
                        'raw': match.group(0),
                        'position': match.start(),
                        'context': context,
                        'type': 'plain'
                    })
            except ValueError:
                pass

        return numbers

    def _extract_source_numbers(
        self,
        source_page: Optional[Dict],
        previous_pages: List[Dict],
        all_source_pages: List[Dict],
        current_page_number: int
    ) -> Set[float]:
        """
        Extract all numbers from source pages

        Includes:
        - Current source page
        - Previous source pages (up to current_page_number)
        - OCR text from images
        - Table data
        """
        source_numbers = set()

        # Extract from current source page
        if source_page:
            source_numbers.update(self._extract_numbers_from_source_page(source_page))

        # Extract from all previous source pages
        if all_source_pages:
            for page in all_source_pages:
                page_num = page.get('page_number', 0)
                if page_num <= current_page_number:
                    source_numbers.update(self._extract_numbers_from_source_page(page))

        return source_numbers

    def _extract_numbers_from_source_page(self, page: Dict) -> Set[float]:
        """Extract all numbers from a single source page"""
        numbers = set()

        # Extract from content blocks
        content_blocks = page.get('content_blocks', [])
        for block in content_blocks:
            block_type = block.get('type')

            # Extract from text
            if block_type in ['paragraph', 'heading', 'title', 'subtitle']:
                text = block.get('text', '')
                extracted = self._extract_numbers(text)
                numbers.update(num['value'] for num in extracted)

            # Extract from OCR text
            elif block_type == 'image':
                ocr_text = block.get('ocr_text', '')
                extracted = self._extract_numbers(ocr_text)
                numbers.update(num['value'] for num in extracted)

            # Extract from table data
            elif block_type == 'table':
                table_data = block.get('table_data', {})
                rows = table_data.get('rows', [])
                for row in rows:
                    for cell in row:
                        extracted = self._extract_numbers(str(cell))
                        numbers.update(num['value'] for num in extracted)

        return numbers

    def _validate_numbers(
        self,
        generated_numbers: List[Dict],
        source_numbers: Set[float],
        content: str,
        current_page_number: int,
        result: ValidationResult
    ):
        """
        Validate that generated numbers come from source

        For each number in generated content:
        1. Check if it exists in source pages
        2. If not found, check if it's a calculation result
        3. If neither, flag as potential hallucination
        """
        for num_info in generated_numbers:
            value = num_info['value']
            raw = num_info['raw']
            context = num_info['context']

            # Check if number exists in source (with tolerance for rounding)
            found_in_source = self._is_number_in_source(value, source_numbers)

            if not found_in_source:
                # Check if it's a calculation result
                is_calculation = self._is_calculation_result(value, source_numbers)

                if not is_calculation:
                    # Potential hallucination - flag as warning (not error)
                    # Some numbers might be legitimate (e.g., intermediate calculations)
                    result.add_warning(
                        issue_type='number_not_in_source',
                        message=f'Number {raw} not found in source pages',
                        context=context,
                        location={'page': current_page_number, 'value': value},
                        suggestion=f'Verify {raw} comes from source pages or is a correct calculation. Cite the source page.'
                    )

    def _is_number_in_source(self, value: float, source_numbers: Set[float],
                            tolerance: float = 0.01) -> bool:
        """
        Check if number exists in source (with tolerance for rounding)

        Args:
            value: Number to check
            source_numbers: Set of numbers from source
            tolerance: Relative tolerance (default 1%)

        Returns:
            True if number found in source
        """
        for source_num in source_numbers:
            # Exact match
            if value == source_num:
                return True

            # Relative tolerance match (for rounding)
            if source_num != 0:
                relative_diff = abs(value - source_num) / abs(source_num)
                if relative_diff <= tolerance:
                    return True

        return False

    def _is_calculation_result(self, value: float, source_numbers: Set[float]) -> bool:
        """
        Check if number is a calculation result from source numbers

        Simple heuristic: Check if value can be obtained by:
        - Addition/subtraction of 2 source numbers
        - Multiplication/division of 2 source numbers

        This is not exhaustive but catches common cases.
        """
        source_list = list(source_numbers)

        # Check pairwise operations
        for i, num1 in enumerate(source_list):
            for num2 in source_list[i+1:]:
                # Addition
                if abs(value - (num1 + num2)) < 0.01:
                    return True

                # Subtraction
                if abs(value - (num1 - num2)) < 0.01:
                    return True
                if abs(value - (num2 - num1)) < 0.01:
                    return True

                # Multiplication
                if abs(value - (num1 * num2)) < 0.01:
                    return True

                # Division
                if num2 != 0 and abs(value - (num1 / num2)) < 0.01:
                    return True
                if num1 != 0 and abs(value - (num2 / num1)) < 0.01:
                    return True

        return False


def validate_accuracy(
    page: Dict,
    current_page_number: int,
    source_page: Optional[Dict] = None,
    previous_pages: Optional[List[Dict]] = None,
    all_source_pages: Optional[List[Dict]] = None,
    subject_config: Optional[SubjectConfig] = None
) -> ValidationResult:
    """
    Convenience function to validate numerical accuracy

    Args:
        page: Generated page dict
        current_page_number: Current page number
        source_page: Source page data
        previous_pages: Previous generated pages
        all_source_pages: All source pages
        subject_config: Subject configuration

    Returns:
        ValidationResult
    """
    validator = AccuracyValidator(subject_config=subject_config)
    result = validator.validate({
        'page': page,
        'current_page_number': current_page_number,
        'source_page': source_page,
        'previous_pages': previous_pages or [],
        'all_source_pages': all_source_pages or []
    })

    return result


if __name__ == "__main__":
    print("AccuracyValidator module loaded successfully")
    print("Use validate_accuracy(page, current_page_number, source_page, previous_pages, all_source_pages, subject_config) to validate accuracy")
