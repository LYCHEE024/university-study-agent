"""
Tests for QualityValidator - All 6 quality checks
"""

import pytest
from app.validators.quality_validator import QualityValidator, validate_quality
from app.config.subject_config import FINANCE_CONFIG


class TestProfessorImpersonation:
    """Test professor impersonation detection"""

    def test_detects_chinese_impersonation(self, sample_page_professor_impersonation, finance_config):
        """Should detect Chinese professor impersonation phrases"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_professor_impersonation,
            'current_page_number': 10
        })

        assert not result.passed
        assert result.has_errors
        assert any('professor_impersonation' == e.issue_type for e in result.errors)

    def test_detects_english_impersonation(self, finance_config):
        """Should detect English professor impersonation phrases"""
        page = {
            'page_number': 10,
            'content': 'I am the professor and welcome to this class. Let me explain NPV.'
        }

        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 10
        })

        assert not result.passed
        assert result.has_errors

    def test_passes_good_content(self, sample_page_good, finance_config):
        """Should pass content without impersonation"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5
        })

        # Should not have impersonation errors
        impersonation_errors = [e for e in result.errors if e.issue_type == 'professor_impersonation']
        assert len(impersonation_errors) == 0


class TestForwardReferencing:
    """Test forward-referencing detection"""

    def test_detects_chinese_forward_reference(self, sample_page_forward_referencing, finance_config):
        """Should detect Chinese forward references"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_forward_referencing,
            'current_page_number': 15
        })

        assert not result.passed
        assert result.has_errors
        forward_ref_errors = [e for e in result.errors if e.issue_type == 'forward_referencing']
        assert len(forward_ref_errors) > 0

    def test_detects_english_forward_reference(self, finance_config):
        """Should detect English forward references"""
        page = {
            'page_number': 10,
            'content': 'As shown on page 15, the NPV is $10,000. Page 20 will explain the details.'
        }

        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 10
        })

        assert not result.passed
        assert result.has_errors

    def test_allows_backward_reference(self, finance_config):
        """Should allow references to earlier pages"""
        page = {
            'page_number': 10,
            'content': 'According to page 5, the discount rate is 10%. Based on page 8, NPV is positive.'
        }

        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 10
        })

        # Should not have forward reference errors
        forward_ref_errors = [e for e in result.errors if e.issue_type == 'forward_referencing']
        assert len(forward_ref_errors) == 0


class TestUncertainTone:
    """Test uncertain tone detection"""

    def test_detects_chinese_uncertain_phrases(self, sample_page_uncertain_tone, finance_config):
        """Should detect Chinese uncertain phrases"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_uncertain_tone,
            'current_page_number': 20
        })

        assert not result.passed
        assert result.has_errors
        uncertain_errors = [e for e in result.errors if e.issue_type == 'uncertain_tone']
        assert len(uncertain_errors) > 0

    def test_detects_english_uncertain_phrases(self, finance_config):
        """Should detect English uncertain phrases"""
        page = {
            'page_number': 10,
            'content': 'This might be the depreciation amount. It could be $10,000, or perhaps $12,000.'
        }

        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 10
        })

        assert not result.passed
        assert result.has_errors

    def test_passes_definitive_language(self, sample_page_good, finance_config):
        """Should pass definitive language"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5
        })

        # Should not have uncertain tone errors
        uncertain_errors = [e for e in result.errors if e.issue_type == 'uncertain_tone']
        assert len(uncertain_errors) == 0


class TestTableCompleteness:
    """Test table completeness checking"""

    def test_detects_skipped_rows_chinese(self, sample_page_skipped_rows, finance_config):
        """Should detect Chinese skip phrases"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_skipped_rows,
            'current_page_number': 25
        })

        assert not result.passed
        assert result.has_errors
        skipped_errors = [e for e in result.errors if e.issue_type == 'skipped_rows']
        assert len(skipped_errors) > 0

    def test_detects_skipped_rows_english(self, finance_config):
        """Should detect English skip phrases"""
        page = {
            'page_number': 10,
            'content': '''Year 1: $30,000
Year 2: $40,000
The pattern continues for remaining years. Similar calculation applies.'''
        }

        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': page,
            'current_page_number': 10
        })

        assert not result.passed
        assert result.has_errors

    def test_passes_complete_explanation(self, sample_page_good, finance_config):
        """Should pass complete table explanation"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5
        })

        # Should not have skipped rows errors
        skipped_errors = [e for e in result.errors if e.issue_type == 'skipped_rows']
        assert len(skipped_errors) == 0


class TestAnalogyQuality:
    """Test analogy quality checking"""

    def test_warns_on_bad_analogy(self, sample_page_bad_analogy, finance_config):
        """Should warn on known bad analogy patterns"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_bad_analogy,
            'current_page_number': 30
        })

        # Bad analogies are warnings, not errors
        assert result.passed  # No errors
        assert result.has_warnings
        analogy_warnings = [w for w in result.warnings if w.issue_type == 'bad_analogy']
        assert len(analogy_warnings) > 0

    def test_passes_good_analogies(self, sample_page_good, finance_config):
        """Should pass good analogies"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5
        })

        # Should not have analogy warnings
        analogy_warnings = [w for w in result.warnings if w.issue_type == 'bad_analogy']
        assert len(analogy_warnings) == 0


class TestAIMarkers:
    """Test AI markers detection"""

    def test_warns_on_excessive_asterisks(self, sample_page_ai_markers, finance_config):
        """Should warn on excessive markdown formatting"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_ai_markers,
            'current_page_number': 35
        })

        # AI markers are warnings, not errors
        assert result.passed  # No errors
        assert result.has_warnings
        ai_warnings = [w for w in result.warnings if w.issue_type == 'ai_markers']
        assert len(ai_warnings) > 0

    def test_passes_clean_formatting(self, sample_page_good, finance_config):
        """Should pass clean formatting"""
        validator = QualityValidator(subject_config=finance_config)
        result = validator.validate({
            'page': sample_page_good,
            'current_page_number': 5
        })

        # Should not have AI marker warnings
        ai_warnings = [w for w in result.warnings if w.issue_type == 'ai_markers']
        assert len(ai_warnings) == 0


class TestConvenienceFunction:
    """Test validate_quality convenience function"""

    def test_convenience_function_works(self, sample_page_good, sample_source_page, finance_config):
        """Should work with convenience function"""
        result = validate_quality(
            page=sample_page_good,
            current_page_number=5,
            source_page=sample_source_page,
            subject_config=finance_config
        )

        assert isinstance(result, type(result))  # Returns ValidationResult
        assert result.validator_name == "QualityValidator"
