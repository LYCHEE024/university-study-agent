"""
Quality Reporter - Generate comprehensive quality reports

Calculates quality metrics and generates reports for generated documents:
- Accuracy score (40% weight)
- Completeness score (30% weight)
- Professionalism score (20% weight)
- Subject alignment score (10% weight)
- Overall quality score (weighted average, must be >= 0.95 to pass)
"""

from typing import Dict, List, Any
from datetime import datetime
import logging

from app.validators import ValidationResult

logger = logging.getLogger(__name__)


class QualityReporter:
    """
    Generates quality reports for generated documents

    Purpose: Provide visibility into generation quality with actionable metrics
    """

    def __init__(self, quality_threshold: float = 0.95):
        """
        Initialize quality reporter

        Args:
            quality_threshold: Minimum overall score to pass (default: 0.95)
        """
        self.quality_threshold = quality_threshold

    def generate_report(
        self,
        pages: List[Dict],
        validation_results: List[ValidationResult],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive quality report

        Args:
            pages: List of generated pages with validation metadata
            validation_results: List of validation results for all pages
            metadata: Document metadata (subject, week, etc.)

        Returns:
            Quality report dict
        """
        logger.info("Generating quality report...")

        # Calculate metrics
        accuracy_score = self._calculate_accuracy_score(pages, validation_results)
        completeness_score = self._calculate_completeness_score(pages, metadata)
        professionalism_score = self._calculate_professionalism_score(validation_results)
        subject_alignment_score = self._calculate_subject_alignment_score(pages, metadata)

        # Calculate weighted overall score
        overall_score = (
            accuracy_score * 0.40 +
            completeness_score * 0.30 +
            professionalism_score * 0.20 +
            subject_alignment_score * 0.10
        )

        # Determine pass/fail
        passed = overall_score >= self.quality_threshold

        # Collect all errors and warnings
        all_errors = []
        all_warnings = []
        for result in validation_results:
            all_errors.extend([
                {
                    'type': e.issue_type,
                    'message': e.message,
                    'context': e.context,
                    'location': e.location
                }
                for e in result.errors
            ])
            all_warnings.extend([
                {
                    'type': w.issue_type,
                    'message': w.message,
                    'context': w.context,
                    'location': w.location
                }
                for w in result.warnings
            ])

        # Generate recommendations
        recommendations = self._generate_recommendations(
            accuracy_score, completeness_score, professionalism_score,
            subject_alignment_score, all_errors, all_warnings
        )

        # Build report
        report = {
            'generated_at': datetime.now().isoformat(),
            'overall_status': 'PASSED' if passed else 'FAILED',
            'overall_score': round(overall_score, 3),
            'quality_threshold': self.quality_threshold,
            'scores': {
                'accuracy': {
                    'score': round(accuracy_score, 3),
                    'weight': 0.40,
                    'description': 'Numbers match source, no hallucinations'
                },
                'completeness': {
                    'score': round(completeness_score, 3),
                    'weight': 0.30,
                    'description': 'All content covered, no skipped sections'
                },
                'professionalism': {
                    'score': round(professionalism_score, 3),
                    'weight': 0.20,
                    'description': 'No impersonation, definitive tone, clean formatting'
                },
                'subject_alignment': {
                    'score': round(subject_alignment_score, 3),
                    'weight': 0.10,
                    'description': 'Appropriate analogies and terminology for subject'
                }
            },
            'validation_summary': {
                'total_pages': len(pages),
                'pages_with_errors': len([p for p in pages if p.get('validation', {}).get('errors_count', 0) > 0]),
                'pages_with_warnings': len([p for p in pages if p.get('validation', {}).get('warnings_count', 0) > 0]),
                'total_errors': len(all_errors),
                'total_warnings': len(all_warnings),
                'retry_count': sum(p.get('validation', {}).get('retry_count', 0) for p in pages)
            },
            'errors': all_errors,
            'warnings': all_warnings,
            'recommendations': recommendations,
            'metadata': metadata
        }

        logger.info(f"Quality report generated: {report['overall_status']} (score: {overall_score:.3f})")
        return report

    def _calculate_accuracy_score(
        self,
        pages: List[Dict],
        validation_results: List[ValidationResult]
    ) -> float:
        """
        Calculate accuracy score (40% weight)

        Based on:
        - Number validation pass rate
        - Absence of forward-referencing
        - Absence of uncertain tone
        """
        if not pages:
            return 0.0

        # Count pages that passed accuracy validation
        pages_passed_accuracy = sum(
            1 for p in pages
            if p.get('validation', {}).get('accuracy_passed', False)
        )

        # Count pages without forward-referencing or uncertain tone
        forward_ref_errors = sum(
            1 for result in validation_results
            for e in result.errors
            if e.issue_type in ['forward_referencing', 'uncertain_tone']
        )

        # Calculate score
        accuracy_rate = pages_passed_accuracy / len(pages)
        error_penalty = min(forward_ref_errors * 0.1, 0.5)  # Max 50% penalty

        score = max(0.0, accuracy_rate - error_penalty)
        return score

    def _calculate_completeness_score(
        self,
        pages: List[Dict],
        metadata: Dict[str, Any]
    ) -> float:
        """
        Calculate completeness score (30% weight)

        Based on:
        - All pages generated (no skipped pages)
        - No skipped table rows
        - Adequate word count per page
        """
        if not pages:
            return 0.0

        # Check for skipped rows
        skipped_row_count = sum(
            p.get('validation', {}).get('errors_count', 0)
            for p in pages
            # This is a simplification - ideally check specific error types
        )

        # Check word count adequacy (average should be > 200 words per page)
        avg_word_count = sum(p.get('word_count', 0) for p in pages) / len(pages)
        word_count_score = min(avg_word_count / 200, 1.0)

        # Calculate score
        skipped_penalty = min(skipped_row_count * 0.1, 0.5)
        score = max(0.0, word_count_score - skipped_penalty)

        return score

    def _calculate_professionalism_score(
        self,
        validation_results: List[ValidationResult]
    ) -> float:
        """
        Calculate professionalism score (20% weight)

        Based on:
        - No professor impersonation
        - No AI markers
        - Clean formatting
        """
        if not validation_results:
            return 1.0

        # Count professionalism violations
        impersonation_count = sum(
            1 for result in validation_results
            for e in result.errors
            if e.issue_type == 'professor_impersonation'
        )

        ai_marker_count = sum(
            1 for result in validation_results
            for w in result.warnings
            if w.issue_type == 'ai_markers'
        )

        # Calculate score (impersonation is critical, AI markers are minor)
        impersonation_penalty = min(impersonation_count * 0.5, 1.0)  # Severe penalty
        ai_marker_penalty = min(ai_marker_count * 0.05, 0.2)  # Minor penalty

        score = max(0.0, 1.0 - impersonation_penalty - ai_marker_penalty)
        return score

    def _calculate_subject_alignment_score(
        self,
        pages: List[Dict],
        metadata: Dict[str, Any]
    ) -> float:
        """
        Calculate subject alignment score (10% weight)

        Based on:
        - Appropriate analogies for subject
        - Subject-specific terminology used
        """
        if not pages:
            return 1.0

        # Count bad analogy warnings
        # This is a simplification - ideally check validation results
        bad_analogy_count = sum(
            p.get('validation', {}).get('warnings_count', 0)
            for p in pages
        ) // 2  # Rough estimate

        # Calculate score
        analogy_penalty = min(bad_analogy_count * 0.1, 0.5)
        score = max(0.0, 1.0 - analogy_penalty)

        return score

    def _generate_recommendations(
        self,
        accuracy_score: float,
        completeness_score: float,
        professionalism_score: float,
        subject_alignment_score: float,
        errors: List[Dict],
        warnings: List[Dict]
    ) -> List[str]:
        """Generate actionable recommendations based on scores"""
        recommendations = []

        # Accuracy recommendations
        if accuracy_score < 0.9:
            recommendations.append(
                "⚠️  Accuracy: Review number validation. Ensure all numbers come from source pages."
            )
            if any(e['type'] == 'forward_referencing' for e in errors):
                recommendations.append(
                    "🚨 Critical: Fix forward-referencing errors. Only reference current and earlier pages."
                )
            if any(e['type'] == 'uncertain_tone' for e in errors):
                recommendations.append(
                    "🚨 Critical: Replace uncertain language with definitive explanations."
                )

        # Completeness recommendations
        if completeness_score < 0.9:
            recommendations.append(
                "⚠️  Completeness: Ensure all table rows are explained. Increase content depth."
            )
            if any(e['type'] == 'skipped_rows' for e in errors):
                recommendations.append(
                    "🚨 Critical: Explain every table row. Do not skip with phrases like '类似的计算'."
                )

        # Professionalism recommendations
        if professionalism_score < 0.9:
            recommendations.append(
                "⚠️  Professionalism: Review tone and formatting."
            )
            if any(e['type'] == 'professor_impersonation' for e in errors):
                recommendations.append(
                    "🚨 Critical: Remove first-person professor language. Write in third-person."
                )
            if any(w['type'] == 'ai_markers' for w in warnings):
                recommendations.append(
                    "💡 Suggestion: Clean up markdown formatting. Remove excessive asterisks."
                )

        # Subject alignment recommendations
        if subject_alignment_score < 0.9:
            recommendations.append(
                "⚠️  Subject Alignment: Review analogies for accuracy and appropriateness."
            )
            if any(w['type'] == 'bad_analogy' for w in warnings):
                recommendations.append(
                    "💡 Suggestion: Improve analogies. Ensure structure mapping is accurate."
                )

        # Overall recommendation
        if not recommendations:
            recommendations.append("✅ Excellent quality! No major issues detected.")

        return recommendations

    def format_report_text(self, report: Dict[str, Any]) -> str:
        """
        Format report as human-readable text

        Args:
            report: Quality report dict

        Returns:
            Formatted text report
        """
        lines = []

        # Header
        lines.append("=" * 80)
        lines.append("QUALITY REPORT")
        lines.append("=" * 80)
        lines.append(f"Generated: {report['generated_at']}")
        lines.append(f"Status: {report['overall_status']}")
        lines.append(f"Overall Score: {report['overall_score']:.3f} (threshold: {report['quality_threshold']})")
        lines.append("")

        # Scores
        lines.append("QUALITY SCORES:")
        lines.append("-" * 80)
        for metric, data in report['scores'].items():
            lines.append(f"{metric.upper()}: {data['score']:.3f} (weight: {data['weight']:.0%})")
            lines.append(f"  {data['description']}")
        lines.append("")

        # Validation summary
        summary = report['validation_summary']
        lines.append("VALIDATION SUMMARY:")
        lines.append("-" * 80)
        lines.append(f"Total Pages: {summary['total_pages']}")
        lines.append(f"Pages with Errors: {summary['pages_with_errors']}")
        lines.append(f"Pages with Warnings: {summary['pages_with_warnings']}")
        lines.append(f"Total Errors: {summary['total_errors']}")
        lines.append(f"Total Warnings: {summary['total_warnings']}")
        lines.append(f"Retry Count: {summary['retry_count']}")
        lines.append("")

        # Recommendations
        lines.append("RECOMMENDATIONS:")
        lines.append("-" * 80)
        for rec in report['recommendations']:
            lines.append(f"  {rec}")
        lines.append("")

        lines.append("=" * 80)

        return "\n".join(lines)


if __name__ == "__main__":
    print("QualityReporter module loaded successfully")
    print("Use QualityReporter() to create a reporter instance")
