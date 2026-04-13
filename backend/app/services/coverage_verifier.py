"""
Coverage Verifier Service - Verify complete content coverage in generated documents

This service ensures that the generated learning document covers 100% of the
original content, with no omissions. It checks that every block, image, formula,
and term has been adequately explained.
"""

from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class CoverageVerifier:
    """Verify complete content coverage in generated documents"""

    def verify_coverage(
        self,
        content_map: Dict,
        generated_document: Dict
    ) -> Dict:
        """
        Verify that generated document covers all content

        Args:
            content_map: Content map from ContentMapper
            generated_document: Generated learning document

        Returns:
            Coverage report with gaps identified
            {
                'overall_coverage': 95.5,
                'pages_coverage': [...],
                'missing_content': [...],
                'warnings': [...],
                'passed': True/False
            }
        """
        logger.info("Verifying content coverage...")

        report = {
            'overall_coverage': 0.0,
            'pages_coverage': [],
            'missing_content': [],
            'warnings': [],
            'passed': False
        }

        total_items = 0
        covered_items = 0

        # Check each page
        for page_map in content_map['pages']:
            page_num = page_map['page_number']

            logger.debug(f"Checking coverage for page {page_num}")

            page_report = self._verify_page_coverage(
                page_map, generated_document, page_num
            )

            report['pages_coverage'].append(page_report)

            # Accumulate totals
            total_items += page_report['total_items']
            covered_items += page_report['covered_items']

            # Add warnings for low coverage
            if page_report['coverage'] < 90:
                report['warnings'].append(
                    f"Page {page_num} has low coverage: {page_report['coverage']:.1f}%"
                )

            # Add missing content
            if page_report['missing_blocks']:
                report['missing_content'].extend([
                    {
                        'page': page_num,
                        'type': 'block',
                        'content': block['content_preview']
                    }
                    for block in page_report['missing_blocks']
                ])

            if page_report['missing_images']:
                report['missing_content'].extend([
                    {
                        'page': page_num,
                        'type': 'image',
                        'ocr': img.get('ocr_text', '')[:50]
                    }
                    for img in page_report['missing_images']
                ])

        # Calculate overall coverage
        report['overall_coverage'] = (
            (covered_items / total_items * 100) if total_items > 0 else 0
        )
        report['passed'] = report['overall_coverage'] >= 100.0

        # Summary
        report['summary'] = {
            'total_items': total_items,
            'covered_items': covered_items,
            'missing_items': total_items - covered_items,
            'coverage_percentage': report['overall_coverage']
        }

        logger.info(
            f"Coverage verification complete: "
            f"{report['overall_coverage']:.1f}% "
            f"({covered_items}/{total_items} items)"
        )

        return report

    def _verify_page_coverage(
        self,
        page_map: Dict,
        generated_document: Dict,
        page_num: int
    ) -> Dict:
        """Verify coverage for a single page"""
        page_report = {
            'page_number': page_num,
            'title': page_map['title'],
            'coverage': 0.0,
            'total_items': 0,
            'covered_items': 0,
            'missing_blocks': [],
            'missing_images': [],
            'missing_formulas': [],
            'missing_terms': []
        }

        # Find page section in generated document
        page_section = self._find_page_section(generated_document, page_num)

        if not page_section:
            logger.warning(f"Page {page_num} not found in generated document")
            page_report['total_items'] = len(page_map['blocks'])
            return page_report

        # Check each block
        for block in page_map['blocks']:
            page_report['total_items'] += 1

            # Check if block is covered in generated doc
            if self._is_block_covered(block, page_section):
                page_report['covered_items'] += 1
            else:
                # Record missing content
                page_report['missing_blocks'].append({
                    'type': block['type'],
                    'content_preview': block['content'][:100]
                })

            # Special checks
            if block['type'] == 'image' and block.get('requires_description'):
                if not self._is_image_described(block, page_section):
                    page_report['missing_images'].append(block)

            if block['type'] == 'formula' and block.get('requires_derivation'):
                if not self._is_formula_derived(block, page_section):
                    page_report['missing_formulas'].append(block)

            # Check technical terms
            for term in block.get('technical_terms', []):
                if not self._is_term_defined(term, generated_document):
                    page_report['missing_terms'].append(term)

        # Calculate page coverage
        page_report['coverage'] = (
            (page_report['covered_items'] / page_report['total_items'] * 100)
            if page_report['total_items'] > 0 else 0
        )

        return page_report

    def _is_block_covered(self, block: Dict, page_section: str) -> bool:
        """Check if a content block is covered in the generated document"""
        # Check if block content appears in explanation
        block_content = block['content'][:50]  # First 50 chars as signature

        if not block_content.strip():
            return True  # Empty blocks considered covered

        # Fuzzy match - check if significant portion appears
        return block_content.lower() in page_section.lower()

    def _is_image_described(self, image_block: Dict, page_section: str) -> bool:
        """Check if an image has a description"""
        # Look for image description indicators
        indicators = [
            'image shows', 'diagram illustrates', 'chart displays',
            'figure depicts', 'visual representation', 'picture shows',
            'photo depicts', 'screenshot shows', 'graph illustrates'
        ]

        return any(indicator in page_section.lower() for indicator in indicators)

    def _is_formula_derived(self, formula_block: Dict, page_section: str) -> bool:
        """Check if a formula has derivation/explanation"""
        formula_text = formula_block['content']

        # Formula should appear in document
        if formula_text not in page_section:
            return False

        # Look for derivation/explanation indicators
        indicators = [
            'derivation', 'where', 'represents', 'formula shows',
            'calculated by', 'equal to', 'defined as', 'means that',
            'equation', 'variable'
        ]

        return any(indicator in page_section.lower() for indicator in indicators)

    def _is_term_defined(self, term: str, generated_document: Dict) -> bool:
        """Check if a technical term is defined"""
        # Look through entire document for term definition
        doc_text = self._flatten_document_text(generated_document)

        # Look for definition patterns
        definition_patterns = [
            f"{term} is defined as",
            f"{term} refers to",
            f"{term} means",
            f"{term}:",
            f"**{term}**",
            f"{term} is a",
            f"{term} represents"
        ]

        return any(pattern.lower() in doc_text.lower() for pattern in definition_patterns)

    def _find_page_section(self, generated_document: Dict, page_num: int) -> str:
        """Find the section of generated document covering this page"""
        # Document structure: { 'pages': [ { 'page_number': X, 'content': '...' } ] }
        pages = generated_document.get('pages', [])

        for page in pages:
            if page.get('page_number') == page_num:
                return page.get('content', '')

        return ""

    def _flatten_document_text(self, generated_document: Dict) -> str:
        """Flatten entire document into single text string"""
        text_parts = []

        pages = generated_document.get('pages', [])
        for page in pages:
            content = page.get('content', '')
            text_parts.append(content)

        return '\n'.join(text_parts)

    def generate_coverage_report(self, coverage_result: Dict) -> str:
        """Generate human-readable coverage report"""
        lines = []

        lines.append("=" * 80)
        lines.append("CONTENT COVERAGE REPORT")
        lines.append("=" * 80)
        lines.append("")

        # Overall summary
        summary = coverage_result['summary']
        lines.append(f"Overall Coverage: {summary['coverage_percentage']:.1f}%")
        lines.append(f"Total Items: {summary['total_items']}")
        lines.append(f"Covered Items: {summary['covered_items']}")
        lines.append(f"Missing Items: {summary['missing_items']}")
        lines.append(f"Status: {'PASSED ✓' if coverage_result['passed'] else 'FAILED ✗'}")
        lines.append("")

        # Warnings
        if coverage_result['warnings']:
            lines.append("WARNINGS:")
            for warning in coverage_result['warnings']:
                lines.append(f"  ⚠ {warning}")
            lines.append("")

        # Page-by-page breakdown
        lines.append("PAGE-BY-PAGE COVERAGE:")
        lines.append("-" * 80)

        for page_report in coverage_result['pages_coverage']:
            lines.append(
                f"Page {page_report['page_number']}: {page_report['title']}"
            )
            lines.append(f"  Coverage: {page_report['coverage']:.1f}%")
            lines.append(
                f"  Items: {page_report['covered_items']}/{page_report['total_items']}"
            )

            if page_report['missing_blocks']:
                lines.append(f"  Missing Blocks: {len(page_report['missing_blocks'])}")

            if page_report['missing_images']:
                lines.append(f"  Missing Image Descriptions: {len(page_report['missing_images'])}")

            if page_report['missing_formulas']:
                lines.append(f"  Missing Formula Derivations: {len(page_report['missing_formulas'])}")

            if page_report['missing_terms']:
                lines.append(
                    f"  Missing Term Definitions: "
                    f"{', '.join(page_report['missing_terms'][:5])}"
                    f"{' ...' if len(page_report['missing_terms']) > 5 else ''}"
                )

            lines.append("")

        lines.append("=" * 80)

        return '\n'.join(lines)


if __name__ == "__main__":
    # Test the coverage verifier
    print("CoverageVerifier module loaded successfully")
    print("This module verifies 100% content coverage in generated documents")
