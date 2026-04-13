"""
Content Mapper Service - Map complete content structure for comprehensive generation

This service creates a hierarchical content map that tracks every piece of content
that needs to be explained, ensuring 100% coverage in the generated learning document.
"""

from typing import Dict, List
import logging
import re

logger = logging.getLogger(__name__)


class ContentMapper:
    """Map complete content structure for comprehensive generation"""

    def map_content(self, processed_data: Dict) -> Dict:
        """
        Create comprehensive content map

        Input: Output from PDFProcessor/PPTProcessor (comprehensive mode)
        Output: Structured content map with coverage tracking

        Returns:
            {
                'document_info': {...},
                'pages': [...],
                'coverage_checklist': {...}
            }
        """
        logger.info("Creating content map for comprehensive generation")

        pages = processed_data['pages']

        content_map = {
            'document_info': {
                'total_pages': len(pages),
                'total_blocks': sum(len(p['content_blocks']) for p in pages),
                'has_images': any(p['metadata'].get('has_images') for p in pages),
                'has_formulas': any(p['metadata'].get('has_formulas') for p in pages)
            },
            'pages': [],
            'coverage_checklist': self._build_coverage_checklist(pages)
        }

        # Map each page
        for page in pages:
            mapped_page = self._map_page(page)
            content_map['pages'].append(mapped_page)

        logger.info(f"Content map created: {content_map['document_info']}")

        return content_map

    def _map_page(self, page: Dict) -> Dict:
        """Map a single page with all its content blocks"""
        mapped_page = {
            'page_number': page['page_number'],
            'title': page['title'],
            'blocks': [],
            'requirements': {
                'blocks_to_explain': 0,
                'images_to_describe': 0,
                'formulas_to_derive': 0,
                'terms_to_define': 0
            },
            'coverage_status': {
                'explained': False,
                'blocks_covered': 0,
                'images_covered': 0,
                'formulas_covered': 0,
                'terms_covered': 0
            }
        }

        # Map each content block
        for block in page['content_blocks']:
            mapped_block = self._map_block(block)
            mapped_page['blocks'].append(mapped_block)

            # Update requirements
            if mapped_block['requires_explanation']:
                mapped_page['requirements']['blocks_to_explain'] += 1

            if mapped_block.get('requires_description'):
                mapped_page['requirements']['images_to_describe'] += 1

            if mapped_block.get('requires_derivation'):
                mapped_page['requirements']['formulas_to_derive'] += 1

            mapped_page['requirements']['terms_to_define'] += len(
                mapped_block.get('technical_terms', [])
            )

        return mapped_page

    def _map_block(self, block: Dict) -> Dict:
        """Map a single content block"""
        block_type = block['type']

        mapped_block = {
            'type': block_type,
            'content': block.get('text', ''),
            'requires_explanation': True,
            'covered': False,
            'priority': 3  # Default priority
        }

        # Special handling by type
        if block_type == 'image':
            mapped_block.update({
                'requires_description': True,
                'ocr_text': block.get('ocr_text', ''),
                'context': {
                    'before': block.get('context_before', ''),
                    'after': block.get('context_after', '')
                }
            })
            mapped_block['priority'] = 4  # Images are high priority

        elif block_type == 'formula':
            mapped_block['requires_derivation'] = True
            mapped_block['priority'] = 5  # Formulas are critical

        elif block_type in ['paragraph', 'heading', 'bullet', 'list_item']:
            # Extract technical terms
            terms = self._extract_terms_needing_definition(block.get('text', ''))
            mapped_block['technical_terms'] = terms

            if block_type == 'heading':
                mapped_block['priority'] = 5  # Headings are very important
            elif len(terms) > 3:
                mapped_block['priority'] = 4  # Lots of technical terms

        elif block_type == 'table':
            mapped_block['priority'] = 4  # Tables are important

        return mapped_block

    def _extract_terms_needing_definition(self, text: str) -> List[str]:
        """Extract technical terms that need definition"""
        if not text:
            return []

        terms = []

        # Capitalized words (potential technical terms)
        words = text.split()
        for i, word in enumerate(words):
            if i > 0 and len(word) > 2 and word[0].isupper():
                clean_word = re.sub(r'[^\w]', '', word)
                if clean_word and clean_word not in [
                    'The', 'This', 'That', 'These', 'Those',
                    'And', 'But', 'For', 'With', 'When', 'Where'
                ]:
                    terms.append(clean_word)

        # Acronyms (2-5 capital letters)
        acronyms = re.findall(r'\b[A-Z]{2,5}\b', text)
        terms.extend(acronyms)

        return list(set(terms))  # Remove duplicates

    def _build_coverage_checklist(self, pages: List[Dict]) -> Dict:
        """Build checklist of all content that must be covered"""
        checklist = {
            'total_pages': len(pages),
            'pages_checklist': []
        }

        for page in pages:
            page_check = {
                'page_number': page['page_number'],
                'title': page['title'],
                'items': []
            }

            for block in page['content_blocks']:
                block_type = block['type']

                if block_type in ['paragraph', 'heading', 'bullet', 'list_item']:
                    page_check['items'].append({
                        'type': 'explanation',
                        'content': block.get('text', '')[:100] + '...',
                        'completed': False
                    })

                elif block_type == 'image':
                    page_check['items'].append({
                        'type': 'image_description',
                        'content': f"Image with OCR: {block.get('ocr_text', '')[:50]}...",
                        'completed': False
                    })

                elif block_type == 'formula':
                    page_check['items'].append({
                        'type': 'formula_derivation',
                        'content': block.get('text', ''),
                        'completed': False
                    })

                elif block_type == 'table':
                    page_check['items'].append({
                        'type': 'table_explanation',
                        'content': block.get('text', '')[:100] + '...',
                        'completed': False
                    })

            checklist['pages_checklist'].append(page_check)

        return checklist

    def get_page_summary(self, content_map: Dict, page_number: int) -> Dict:
        """Get summary for a specific page"""
        for page in content_map['pages']:
            if page['page_number'] == page_number:
                return {
                    'page_number': page_number,
                    'title': page['title'],
                    'total_blocks': len(page['blocks']),
                    'requirements': page['requirements'],
                    'coverage_status': page['coverage_status']
                }
        return {}

    def get_document_summary(self, content_map: Dict) -> Dict:
        """Get overall document summary"""
        total_requirements = {
            'blocks_to_explain': 0,
            'images_to_describe': 0,
            'formulas_to_derive': 0,
            'terms_to_define': 0
        }

        total_coverage = {
            'blocks_covered': 0,
            'images_covered': 0,
            'formulas_covered': 0,
            'terms_covered': 0
        }

        for page in content_map['pages']:
            for key in total_requirements:
                total_requirements[key] += page['requirements'][key]
            for key in total_coverage:
                total_coverage[key] += page['coverage_status'][key]

        return {
            'document_info': content_map['document_info'],
            'total_requirements': total_requirements,
            'total_coverage': total_coverage,
            'coverage_percentage': self._calculate_overall_coverage(
                total_requirements, total_coverage
            )
        }

    def _calculate_overall_coverage(
        self,
        requirements: Dict,
        coverage: Dict
    ) -> float:
        """Calculate overall coverage percentage"""
        total_required = sum(requirements.values())
        total_covered = sum(coverage.values())

        if total_required == 0:
            return 100.0

        return (total_covered / total_required) * 100

    def mark_block_covered(
        self,
        content_map: Dict,
        page_number: int,
        block_index: int
    ) -> None:
        """Mark a specific block as covered"""
        for page in content_map['pages']:
            if page['page_number'] == page_number:
                if block_index < len(page['blocks']):
                    block = page['blocks'][block_index]
                    block['covered'] = True
                    page['coverage_status']['blocks_covered'] += 1

                    if block.get('requires_description'):
                        page['coverage_status']['images_covered'] += 1
                    if block.get('requires_derivation'):
                        page['coverage_status']['formulas_covered'] += 1

                    terms_count = len(block.get('technical_terms', []))
                    page['coverage_status']['terms_covered'] += terms_count

                break

    def mark_page_covered(self, content_map: Dict, page_number: int) -> None:
        """Mark an entire page as covered"""
        for page in content_map['pages']:
            if page['page_number'] == page_number:
                page['coverage_status']['explained'] = True
                page['coverage_status']['blocks_covered'] = len(page['blocks'])
                page['coverage_status']['images_covered'] = page['requirements']['images_to_describe']
                page['coverage_status']['formulas_covered'] = page['requirements']['formulas_to_derive']
                page['coverage_status']['terms_covered'] = page['requirements']['terms_to_define']

                # Mark all blocks as covered
                for block in page['blocks']:
                    block['covered'] = True

                break


if __name__ == "__main__":
    # Test the content mapper
    print("ContentMapper module loaded successfully")
    print("This module maps content structure for comprehensive generation")
