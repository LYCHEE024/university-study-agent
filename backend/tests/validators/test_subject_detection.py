"""
Tests for Subject Detection - Auto-detection of academic subjects
"""

import pytest
from app.config.subject_config import (
    SubjectDetector, SubjectType, detect_subject_from_text,
    FINANCE_CONFIG, PHYSICS_CONFIG, CHEMISTRY_CONFIG
)


class TestSubjectDetector:
    """Test subject auto-detection"""

    def test_detects_finance(self):
        """Should detect finance from finance-specific text"""
        text = """
        Net Present Value (NPV) is a fundamental concept in corporate finance.
        The discount rate, cash flow, and investment analysis are critical.
        Portfolio diversification and asset valuation are key topics.
        WACC, IRR, and DCF methods are used for valuation.
        """

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.FINANCE

    def test_detects_physics(self):
        """Should detect physics from physics-specific text"""
        text = """
        Newton's second law states that F = ma, where force equals mass times acceleration.
        Kinetic energy is calculated as KE = 1/2 mv². The velocity is measured in m/s.
        Momentum, force, and energy are fundamental concepts in mechanics.
        Wave interference and particle motion are studied in this course.
        """

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.PHYSICS

    def test_detects_chemistry(self):
        """Should detect chemistry from chemistry-specific text"""
        text = """
        Chemical reactions involve reactants and products. The pH scale measures acidity.
        Molarity is measured in mol/L. Acids like HCl and bases like NaOH react to form salt.
        Catalysts speed up reactions without being consumed. Oxidation and reduction are key.
        """

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.CHEMISTRY

    def test_detects_biology(self):
        """Should detect biology from biology-specific text"""
        text = """
        DNA and RNA are nucleic acids that store genetic information.
        Cells are the basic unit of life. Photosynthesis and respiration are metabolic processes.
        Evolution through natural selection explains biodiversity.
        Enzymes catalyze biochemical reactions in organisms.
        """

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.BIOLOGY

    def test_detects_mathematics(self):
        """Should detect mathematics from math-specific text"""
        text = """
        A function f(x) maps inputs to outputs. The derivative measures rate of change.
        Integration is the inverse of differentiation. Matrices represent linear transformations.
        Theorems, proofs, and lemmas are fundamental to mathematics.
        """

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.MATHEMATICS

    def test_falls_back_to_generic(self):
        """Should fall back to generic for unknown subjects"""
        text = "This is some generic text without specific subject markers."

        detector = SubjectDetector()
        subject = detector.detect_subject(text)

        assert subject == SubjectType.GENERIC

    def test_detects_from_pages(self):
        """Should detect from page dictionaries"""
        pages = [
            {
                'page_number': 1,
                'content_blocks': [
                    {'type': 'paragraph', 'text': 'Net Present Value (NPV) analysis'},
                    {'type': 'paragraph', 'text': 'Cash flow and discount rate calculations'}
                ]
            }
        ]

        detector = SubjectDetector()
        subject = detector.detect_from_pages(pages)

        assert subject == SubjectType.FINANCE

    def test_convenience_function(self):
        """Should work with convenience function"""
        text = "Force equals mass times acceleration. F = ma. Velocity is m/s."

        subject = detect_subject_from_text(text)

        assert subject == SubjectType.PHYSICS


class TestSubjectConfigs:
    """Test subject configurations"""

    def test_finance_config_has_required_fields(self):
        """Finance config should have all required fields"""
        assert FINANCE_CONFIG.subject_type == SubjectType.FINANCE
        assert len(FINANCE_CONFIG.case_study_keywords) > 0
        assert len(FINANCE_CONFIG.number_indicators) > 0
        assert FINANCE_CONFIG.significant_number_threshold == 1000.0
        assert len(FINANCE_CONFIG.analogy_examples) > 0

    def test_physics_config_has_required_fields(self):
        """Physics config should have all required fields"""
        assert PHYSICS_CONFIG.subject_type == SubjectType.PHYSICS
        assert len(PHYSICS_CONFIG.case_study_keywords) > 0
        assert len(PHYSICS_CONFIG.number_indicators) > 0
        assert PHYSICS_CONFIG.significant_number_threshold == 1.0  # Lower than finance
        assert len(PHYSICS_CONFIG.analogy_examples) > 0

    def test_chemistry_config_has_required_fields(self):
        """Chemistry config should have all required fields"""
        assert CHEMISTRY_CONFIG.subject_type == SubjectType.CHEMISTRY
        assert len(CHEMISTRY_CONFIG.case_study_keywords) > 0
        assert len(CHEMISTRY_CONFIG.number_indicators) > 0
        assert len(CHEMISTRY_CONFIG.analogy_examples) > 0
