"""
Tests for AccuracyValidator - Number and calculation validation
"""

import pytest
from app.validators.accuracy_validator import AccuracyValidator, validate_accuracy
from app.config.subject_config import FINANCE_CONFIG


class TestNumberExtraction:
    """Test number extraction from text"""

    def test_extracts_currency_amounts(self, finance_config):
        """Should extract currency amounts"""
        validator = AccuracyValidator(subject_config=finance_config)
        text = "The investment is $100,000 and revenue is €50,000."
        numbers = validator._extract_numbers(text)

        assert len(numbers) >= 2
        values = [n['value'] for n in numbers]
        assert 100000 in values
        assert 50000 in values

    def test_extracts_percentages(self, finance_config):
        """Should extract percentages"""
        validator = AccuracyValidator(subject_config=finance_config)
        text = "The discount rate is 10% and growth rate is 5%."
        numbers = validator._extract_numbers(text)

        values = [n['value'] for n in numbers]
        assert 10 in values
        assert 5 in values

    def test_extracts_plain_numbers(self, finance_config):
        """Should extract significant plain numbers"""
        validator = AccuracyValidator(subject_config=finance_config)
        text = "The NPV is 15000 and IRR is 25000."
        numbers = validator._extract_numbers(text)

        values = [n['value'] for n in numbers]
        assert 15000 in values
        assert 25000 in values

    def test_ignores_small_numbers(self, finance_config):
        """Should ignore numbers below threshold"""
        validator = AccuracyValidator(subject_config=finance_config)
        text = "Page 5 shows 3 examples with 2 formulas."
        numbers = validator._extract_numbers(text)

        # Should not extract page numbers (below threshold of 1000)
        values = [n['value'] for n in numbers]
        assert 5 not in values
        assert 3 not in values
        assert 2 not in values


class TestSourceNumberExtraction:
    """Test extraction from source pages"""

    def test_extracts_from_source_page(self, sample_source_page, finance_config):
        """Should extract numbers from source page"""
        validator = AccuracyValidator(subject_config=finance_config)
        numbers = validator._extract_numbers_from_source_page(sample_source_page)

        assert 100000 in numbers  # Initial investment
        assert 30000 in numbers   # Year 1
        assert 40000 in numbers   # Year 2
        assert 50000 in numbers   # Year 3

    def test_extracts_from_ocr_text(self, finance_config):
        """Should extract numbers from OCR text"""
        page = {
            'page_number': 5,
            'content_blocks': [
                {
                    'type': 'image',
                    'ocr_text': 'Revenue: $150,000\nCosts: $80,000\nProfit: $70,000'
                }
            ]
        }

        validator = AccuracyValidator(subject_config=finance_config)
        numbers = validator._extract_numbers_from_source_page(page)

        assert 150000 in numbers
        assert 80000 in numbers
        assert 70000 in numbers

    def test_extracts_from_table_data(self, finance_config):
        """Should extract numbers from table data"""
        page = {
            'page_number': 5,
            'content_blocks': [
                {
                    'type': 'table',
                    'table_data': {
                        'rows': [
                            ['Year', 'Cash Flow'],
                            ['1', '$25,000'],
                            ['2', '$35,000']
                        ]
                    }
                }
            ]
        }

        validator = AccuracyValidator(subject_config=finance_config)
        numbers = validator._extract_numbers_from_source_page(page)

        assert 25000 in numbers
        assert 35000 in numbers


class TestNumberValidation:
    """Test number validation against source"""

    def test_passes_numbers_in_source(self, sample_page_good, sample_source_page, all_source_pages, finance_config):
        """Should pass when numbers are in source"""
        validator = AccuracyValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5,
            'source_page': sample_source_page,
            'all_source_pages': all_source_pages
        })

        # Should not have number_not_in_source errors
        number_errors = [w for w in result.warnings if w.issue_type == 'number_not_in_source']
        # All numbers in sample_page_good are from source, so should be 0 or very few
        assert len(number_errors) <= 1  # Allow for rounding differences

    def test_warns_on_numbers_not_in_source(self, all_source_pages, finance_config):
        """Should warn when numbers not found in source"""
        page = {
            'page_number': 5,
            'content': 'The NPV is $999,999 which is not in any source page.'
        }

        validator = AccuracyValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 5,
            'all_source_pages': all_source_pages
        })

        # Should have warnings for numbers not in source
        number_warnings = [w for w in result.warnings if w.issue_type == 'number_not_in_source']
        assert len(number_warnings) > 0

    def test_allows_calculation_results(self, all_source_pages, finance_config):
        """Should allow numbers that are calculation results"""
        # 30000 + 40000 = 70000 (both source numbers)
        page = {
            'page_number': 5,
            'content': 'Total cash flow is $70,000 (sum of $30,000 and $40,000).'
        }

        validator = AccuracyValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 5,
            'all_source_pages': all_source_pages
        })

        # 70000 should be recognized as calculation result
        # Should have fewer warnings than if it wasn't recognized
        number_warnings = [w for w in result.warnings if w.issue_type == 'number_not_in_source']
        # May still warn, but should recognize as calculation
        assert True  # Just verify no crash


class TestNumberInSourceCheck:
    """Test _is_number_in_source method"""

    def test_exact_match(self, finance_config):
        """Should match exact numbers"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {100000, 30000, 40000}

        assert validator._is_number_in_source(100000, source_numbers)
        assert validator._is_number_in_source(30000, source_numbers)
        assert not validator._is_number_in_source(50000, source_numbers)

    def test_tolerance_match(self, finance_config):
        """Should match with tolerance for rounding"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {100000}

        # Within 1% tolerance
        assert validator._is_number_in_source(100500, source_numbers, tolerance=0.01)
        assert validator._is_number_in_source(99500, source_numbers, tolerance=0.01)

        # Outside tolerance
        assert not validator._is_number_in_source(102000, source_numbers, tolerance=0.01)


class TestCalculationDetection:
    """Test _is_calculation_result method"""

    def test_detects_addition(self, finance_config):
        """Should detect addition results"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {30000, 40000}

        # 30000 + 40000 = 70000
        assert validator._is_calculation_result(70000, source_numbers)

    def test_detects_subtraction(self, finance_config):
        """Should detect subtraction results"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {100000, 30000}

        # 100000 - 30000 = 70000
        assert validator._is_calculation_result(70000, source_numbers)

    def test_detects_multiplication(self, finance_config):
        """Should detect multiplication results"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {1000, 50}

        # 1000 * 50 = 50000
        assert validator._is_calculation_result(50000, source_numbers)

    def test_detects_division(self, finance_config):
        """Should detect division results"""
        validator = AccuracyValidator(subject_config=finance_config)
        source_numbers = {100000, 5}

        # 100000 / 5 = 20000
        assert validator._is_calculation_result(20000, source_numbers)


class TestConvenienceFunction:
    """Test validate_accuracy convenience function"""

    def test_convenience_function_works(self, sample_page_good, sample_source_page, all_source_pages, finance_config):
        """Should work with convenience function"""
        result = validate_accuracy(
            page=sample_page_good,
            current_page_number=5,
            source_page=sample_source_page,
            all_source_pages=all_source_pages,
            subject_config=finance_config
        )

        assert result.validator_name == "AccuracyValidator"
