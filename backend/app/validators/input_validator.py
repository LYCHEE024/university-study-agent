"""
Input Validator - Pre-generation validation

Validates input data before generation to catch issues early and avoid wasting LLM calls.

Checks:
1. Content completeness - All pages have content blocks
2. OCR text presence - Images have OCR text
3. Structure validation - Content map matches processed data
4. Data integrity - No corrupted or missing data
"""

from typing import Dict, List, Any
import logging

from app.validators import BaseValidator, ValidationResult

logger = logging.getLogger(__name__)


class InputValidator(BaseValidator):
    """
    Validates input data before generation starts

    Purpose: Catch bad inputs before wasting LLM calls
    """

    def __init__(self):
        super().__init__(name="InputValidator")

    def validate(self, data: Dict[str, Any]) -> ValidationResult:
        """
        Validate input data before generation

        Args:
            data: Dictionary containing:
                - processed_data: Processed PDF/PPT data with pages
                - content_map: Content map from ContentMapper

        Returns:
            ValidationResult with any errors found
        """
        result = self._create_result(passed=True)

        processed_data = data.get('processed_data')
        content_map = data.get('content_map')

        if not processed_data:
            result.add_error(
                issue_type='missing_data',
                message='Missing processed_data in input',
                suggestion='Ensure PDF/PPT processing completed successfully'
            )
            return result

        if not content_map:
            result.add_error(
                issue_type='missing_data',
                message='Missing content_map in input',
                suggestion='Ensure ContentMapper.map_content() was called'
            )
            return result

        # Run all validation checks
        self._validate_pages_exist(processed_data, result)
        self._validate_content_blocks(processed_data, result)
        self._validate_ocr_text(processed_data, result)
        self._validate_content_map_structure(content_map, result)
        self._validate_data_consistency(processed_data, content_map, result)

        logger.info(f"Input validation: {result}")
        return result

    def _validate_pages_exist(self, processed_data: Dict, result: ValidationResult):
        """Check that pages exist and are not empty"""
        pages = processed_data.get('pages', [])

        if not pages:
            result.add_error(
                issue_type='missing_content',
                message='No pages found in processed_data',
                suggestion='Check PDF/PPT processing - file may be empty or corrupted'
            )
            return

        if len(pages) == 0:
            result.add_error(
                issue_type='missing_content',
                message='Pages list is empty',
                suggestion='Ensure PDF/PPT has actual content'
            )

        result.add_info(
            issue_type='page_count',
            message=f'Found {len(pages)} pages'
        )

    def _validate_content_blocks(self, processed_data: Dict, result: ValidationResult):
        """Check that all pages have content blocks"""
        pages = processed_data.get('pages', [])
        pages_without_content = []

        for page in pages:
            page_num = page.get('page_number', 'unknown')
            content_blocks = page.get('content_blocks', [])

            if not content_blocks or len(content_blocks) == 0:
                pages_without_content.append(page_num)

        if pages_without_content:
            # Changed from error to warning - blank pages are common in presentations
            result.add_warning(
                issue_type='missing_content',
                message=f'{len(pages_without_content)} pages have no content blocks (likely blank/title slides)',
                location={'pages': pages_without_content[:10]},  # Show first 10
                suggestion='These pages will be skipped during generation'
            )

    def _validate_ocr_text(self, processed_data: Dict, result: ValidationResult):
        """Check that images have OCR text"""
        pages = processed_data.get('pages', [])
        images_without_ocr = []
        total_images = 0

        for page in pages:
            page_num = page.get('page_number', 'unknown')
            content_blocks = page.get('content_blocks', [])

            for block in content_blocks:
                if block.get('type') == 'image':
                    total_images += 1
                    ocr_text = block.get('ocr_text', '')

                    if not ocr_text or len(ocr_text.strip()) == 0:
                        images_without_ocr.append({
                            'page': page_num,
                            'block_index': content_blocks.index(block)
                        })

        if total_images == 0:
            result.add_info(
                issue_type='no_images',
                message='No images found in document'
            )
        else:
            result.add_info(
                issue_type='image_count',
                message=f'Found {total_images} images'
            )

        if images_without_ocr:
            # This is a warning, not an error - OCR might legitimately fail for some images
            result.add_warning(
                issue_type='missing_ocr',
                message=f'{len(images_without_ocr)} images have no OCR text',
                location={'images': images_without_ocr[:5]},  # Show first 5
                suggestion='OCR may have failed - images might be decorative or low quality'
            )

    def _validate_content_map_structure(self, content_map: Dict, result: ValidationResult):
        """Check that content map has required structure"""
        required_keys = ['pages', 'document_info']

        for key in required_keys:
            if key not in content_map:
                result.add_error(
                    issue_type='corrupted_data',
                    message=f'Content map missing required key: {key}',
                    suggestion='Ensure ContentMapper.map_content() completed successfully'
                )

        # Check document_info structure
        doc_info = content_map.get('document_info', {})
        if not doc_info:
            result.add_error(
                issue_type='corrupted_data',
                message='Content map has empty document_info',
                suggestion='ContentMapper may have failed'
            )
            return

        # Check for expected document_info fields
        expected_fields = ['total_pages', 'has_formulas', 'has_images']
        missing_fields = [f for f in expected_fields if f not in doc_info]

        if missing_fields:
            result.add_warning(
                issue_type='incomplete_metadata',
                message=f'Document info missing fields: {", ".join(missing_fields)}',
                suggestion='ContentMapper may need updating'
            )

    def _validate_data_consistency(self, processed_data: Dict, content_map: Dict,
                                   result: ValidationResult):
        """Check that processed_data and content_map are consistent"""
        processed_pages = processed_data.get('pages', [])
        mapped_pages = content_map.get('pages', [])

        if len(processed_pages) != len(mapped_pages):
            result.add_error(
                issue_type='corrupted_data',
                message=f'Page count mismatch: processed_data has {len(processed_pages)} pages, '
                       f'content_map has {len(mapped_pages)} pages',
                suggestion='Re-run PDF/PPT processing and content mapping'
            )
            return

        # Check that page numbers match
        processed_page_nums = {p.get('page_number') for p in processed_pages}
        mapped_page_nums = {p.get('page_number') for p in mapped_pages}

        if processed_page_nums != mapped_page_nums:
            missing_in_map = processed_page_nums - mapped_page_nums
            extra_in_map = mapped_page_nums - processed_page_nums

            if missing_in_map:
                result.add_error(
                    issue_type='corrupted_data',
                    message=f'Pages in processed_data but not in content_map: {sorted(missing_in_map)[:10]}',
                    suggestion='Re-run content mapping'
                )

            if extra_in_map:
                result.add_error(
                    issue_type='corrupted_data',
                    message=f'Pages in content_map but not in processed_data: {sorted(extra_in_map)[:10]}',
                    suggestion='Re-run content mapping'
                )


def validate_input(processed_data: Dict, content_map: Dict) -> ValidationResult:
    """
    Convenience function to validate input data

    Args:
        processed_data: Processed PDF/PPT data
        content_map: Content map from ContentMapper

    Returns:
        ValidationResult

    Raises:
        ValidationError: If validation fails critically
    """
    validator = InputValidator()
    result = validator.validate({
        'processed_data': processed_data,
        'content_map': content_map
    })

    return result


if __name__ == "__main__":
    print("InputValidator module loaded successfully")
    print("Use validate_input(processed_data, content_map) to validate inputs")
