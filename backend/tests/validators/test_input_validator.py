"""
Tests for InputValidator - Pre-generation validation
"""

import pytest
from app.validators.input_validator import InputValidator, validate_input


class TestInputValidator:
    """Test input validation"""

    def test_validates_complete_input(self):
        """Should pass with complete valid input"""
        processed_data = {
            'pages': [
                {
                    'page_number': 1,
                    'content_blocks': [
                        {'type': 'paragraph', 'text': 'Test content'}
                    ]
                }
            ]
        }

        content_map = {
            'document_info': {
                'total_pages': 1,
                'has_formulas': False,
                'has_images': False
            },
            'pages': [
                {'page_number': 1, 'blocks': []}
            ]
        }

        validator = InputValidator()
        result = validator.validate({
            'processed_data': processed_data,
            'content_map': content_map
        })

        assert result.passed

    def test_fails_missing_processed_data(self):
        """Should fail when processed_data is missing"""
        validator = InputValidator()
        result = validator.validate({
            'content_map': {}
        })

        assert not result.passed
        assert result.has_errors

    def test_fails_missing_content_map(self):
        """Should fail when content_map is missing"""
        validator = InputValidator()
        result = validator.validate({
            'processed_data': {}
        })

        assert not result.passed
        assert result.has_errors

    def test_fails_empty_pages(self):
        """Should fail when pages are empty"""
        processed_data = {'pages': []}
        content_map = {
            'document_info': {'total_pages': 0},
            'pages': []
        }

        validator = InputValidator()
        result = validator.validate({
            'processed_data': processed_data,
            'content_map': content_map
        })

        assert not result.passed

    def test_warns_missing_ocr(self):
        """Should warn when images have no OCR text"""
        processed_data = {
            'pages': [
                {
                    'page_number': 1,
                    'content_blocks': [
                        {'type': 'image', 'ocr_text': ''}
                    ]
                }
            ]
        }

        content_map = {
            'document_info': {'total_pages': 1},
            'pages': [{'page_number': 1}]
        }

        validator = InputValidator()
        result = validator.validate({
            'processed_data': processed_data,
            'content_map': content_map
        })

        assert result.has_warnings

    def test_convenience_function(self):
        """Should work with convenience function"""
        processed_data = {
            'pages': [
                {'page_number': 1, 'content_blocks': [{'type': 'paragraph', 'text': 'Test'}]}
            ]
        }
        content_map = {
            'document_info': {'total_pages': 1},
            'pages': [{'page_number': 1}]
        }

        result = validate_input(processed_data, content_map)
        assert result.validator_name == "InputValidator"
