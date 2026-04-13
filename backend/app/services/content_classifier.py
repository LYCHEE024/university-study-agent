"""
Content Classifier Service - Classify content blocks as academic or metadata

This service filters content blocks BEFORE comprehensive generation to:
- Identify academic content (needs comprehensive explanation)
- Identify metadata/administrative content (skip or minimal explanation)
- Reduce wasted tokens on irrelevant explanations
"""

from typing import Dict, List
import re
import logging

logger = logging.getLogger(__name__)


class ContentClassifier:
    """Classify content blocks as academic content or metadata"""

    def __init__(self):
        """Initialize classifier with patterns for metadata detection"""

        # Patterns that indicate METADATA (should be skipped)
        self.metadata_patterns = {
            'course_code': [
                r'^[A-Z]{2,4}\s*\d{4}',  # e.g., "EF5050", "ACCT 3708"
                r'^[A-Z]{2,4}-\d{4}',     # e.g., "CS-101"
            ],
            'instructor': [
                r'instructor:?\s*[\w\s]+',
                r'professor:?\s*[\w\s]+',
                r'lecturer:?\s*[\w\s]+',
                r'taught by:?\s*[\w\s]+',
            ],
            'page_number': [
                r'^\d+\s*/\s*\d+$',       # e.g., "1 / 78"
                r'^page\s+\d+',
                r'^slide\s+\d+',
            ],
            'academic_term': [
                r'(fall|spring|summer|winter)\s*,?\s*\d{4}',
                r'semester\s*\d',
                r'term\s*\d',
            ],
            'university_info': [
                r'university of',
                r'college of',
                r'school of',
                r'department of',
            ],
            'date_time': [
                r'\d{1,2}[:/]\d{1,2}[:/]\d{2,4}',  # dates
                r'\d{1,2}:\d{2}\s*(am|pm)?',        # times
            ]
        }

        # Keywords that indicate ACADEMIC CONTENT (should be explained)
        self.academic_keywords = [
            'definition', 'theorem', 'formula', 'equation', 'proof',
            'example', 'solution', 'calculate', 'derive', 'show that',
            'given', 'find', 'solve', 'compute', 'determine',
            'concept', 'theory', 'model', 'principle', 'law',
            'property', 'characteristic', 'feature', 'attribute',
            'method', 'approach', 'technique', 'strategy', 'algorithm'
        ]

        logger.info("ContentClassifier initialized")

    def classify_content_blocks(
        self,
        content_blocks: List[Dict],
        page_number: int
    ) -> List[Dict]:
        """
        Classify content blocks and mark which need comprehensive explanation

        Args:
            content_blocks: List of content blocks from processed data
            page_number: Page number being processed

        Returns:
            List of content blocks with added 'needs_explanation' field
        """
        classified_blocks = []

        for block in content_blocks:
            block_copy = block.copy()

            # Classify the block
            classification = self._classify_block(block, page_number)

            block_copy['needs_explanation'] = classification['needs_explanation']
            block_copy['classification_type'] = classification['type']
            block_copy['classification_reason'] = classification['reason']

            classified_blocks.append(block_copy)

        # Log classification summary
        explained_count = sum(1 for b in classified_blocks if b['needs_explanation'])
        skipped_count = len(classified_blocks) - explained_count

        logger.info(
            f"Page {page_number}: {explained_count} blocks need explanation, "
            f"{skipped_count} blocks classified as metadata"
        )

        return classified_blocks

    def _classify_block(self, block: Dict, page_number: int) -> Dict:
        """
        Classify a single content block

        Returns:
            {
                'needs_explanation': bool,
                'type': str,  # 'academic' or 'metadata'
                'reason': str  # explanation of classification
            }
        """
        text = block.get('text', '').strip()
        block_type = block.get('type', '')

        # Images always need explanation, regardless of text content
        if block_type == 'image':
            return {
                'needs_explanation': True,
                'type': 'academic',
                'reason': 'Image/diagram - requires visual explanation'
            }

        # Empty blocks don't need explanation
        if not text:
            return {
                'needs_explanation': False,
                'type': 'empty',
                'reason': 'Empty block'
            }

        # Check if it's metadata
        metadata_check = self._is_metadata(text, block_type, page_number)
        if metadata_check['is_metadata']:
            return {
                'needs_explanation': False,
                'type': 'metadata',
                'reason': metadata_check['reason']
            }

        # Check if it's academic content
        academic_check = self._is_academic_content(text, block_type)
        if academic_check['is_academic']:
            return {
                'needs_explanation': True,
                'type': 'academic',
                'reason': academic_check['reason']
            }

        # Default: if uncertain, include it (better to over-explain than under-explain)
        return {
            'needs_explanation': True,
            'type': 'academic',
            'reason': 'Default classification - content appears educational'
        }

    def _is_metadata(self, text: str, block_type: str, page_number: int) -> Dict:
        """
        Check if text is metadata that doesn't need explanation

        Returns:
            {'is_metadata': bool, 'reason': str}
        """
        text_lower = text.lower()

        # Check each metadata pattern
        for category, patterns in self.metadata_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    return {
                        'is_metadata': True,
                        'reason': f'Matches {category} pattern'
                    }

        # Very short text (< 10 chars) that's just a title/heading
        if len(text) < 10 and block_type in ['title', 'heading']:
            # Check if it's ONLY a course code or page number
            if re.match(r'^[A-Z]{2,4}\s*\d{4}$', text):
                return {
                    'is_metadata': True,
                    'reason': 'Short course code in title'
                }

        # Page 1 title slides often contain only metadata
        if page_number == 1 and block_type in ['title', 'subtitle']:
            # If it's just a course code + title, it's metadata
            if re.search(r'^[A-Z]{2,4}\s*\d{4}:', text):
                return {
                    'is_metadata': True,
                    'reason': 'Title slide metadata'
                }

        return {'is_metadata': False, 'reason': ''}

    def _is_academic_content(self, text: str, block_type: str) -> Dict:
        """
        Check if text is academic content that needs comprehensive explanation

        Returns:
            {'is_academic': bool, 'reason': str}
        """
        text_lower = text.lower()

        # Images always need explanation
        if block_type == 'image':
            return {
                'is_academic': True,
                'reason': 'Image/diagram - requires visual explanation'
            }

        # Formulas always need explanation
        if block_type == 'formula':
            return {
                'is_academic': True,
                'reason': 'Mathematical formula - requires derivation'
            }

        # Check for academic keywords
        for keyword in self.academic_keywords:
            if keyword in text_lower:
                return {
                    'is_academic': True,
                    'reason': f'Contains academic keyword: {keyword}'
                }

        # Long paragraphs (> 50 chars) are usually academic content
        if len(text) > 50 and block_type in ['paragraph', 'list_item', 'bullet']:
            return {
                'is_academic': True,
                'reason': 'Substantive paragraph - likely academic content'
            }

        # Lists with multiple items
        if block_type in ['list_item', 'bullet']:
            return {
                'is_academic': True,
                'reason': 'List content - likely contains key concepts'
            }

        return {'is_academic': False, 'reason': ''}

    def get_academic_blocks_only(self, classified_blocks: List[Dict]) -> List[Dict]:
        """
        Filter to return only blocks that need comprehensive explanation

        Args:
            classified_blocks: Blocks with classification metadata

        Returns:
            List of blocks where needs_explanation=True
        """
        academic_blocks = [
            block for block in classified_blocks
            if block.get('needs_explanation', True)
        ]

        logger.debug(
            f"Filtered {len(classified_blocks)} blocks to "
            f"{len(academic_blocks)} academic blocks"
        )

        return academic_blocks

    def get_classification_summary(self, classified_blocks: List[Dict]) -> Dict:
        """
        Generate summary of classification results

        Returns:
            {
                'total_blocks': int,
                'academic_blocks': int,
                'metadata_blocks': int,
                'metadata_types': {category: count}
            }
        """
        total = len(classified_blocks)
        academic = sum(1 for b in classified_blocks if b.get('needs_explanation', True))
        metadata = total - academic

        # Count metadata by type
        metadata_types = {}
        for block in classified_blocks:
            if not block.get('needs_explanation', True):
                block_type = block.get('classification_reason', 'unknown')
                metadata_types[block_type] = metadata_types.get(block_type, 0) + 1

        return {
            'total_blocks': total,
            'academic_blocks': academic,
            'metadata_blocks': metadata,
            'metadata_types': metadata_types
        }


if __name__ == "__main__":
    # Test the classifier
    print("ContentClassifier module loaded successfully")

    classifier = ContentClassifier()

    # Test cases
    test_blocks = [
        {'text': 'EF5050: Derivatives & Risk Management', 'type': 'title'},
        {'text': 'Instructor: James O\'Donovan', 'type': 'subtitle'},
        {'text': 'Fall, 2025', 'type': 'subtitle'},
        {'text': '1 / 78', 'type': 'paragraph'},
        {'text': 'The Black-Scholes-Merton model is used to price European options...', 'type': 'paragraph'},
        {'text': 'Formula: C = S*N(d1) - K*e^(-rT)*N(d2)', 'type': 'formula'},
    ]

    classified = classifier.classify_content_blocks(test_blocks, page_number=1)

    print("\nClassification Results:")
    for block in classified:
        print(f"- '{block['text'][:50]}...' -> "
              f"Explain: {block['needs_explanation']} ({block['classification_reason']})")

    summary = classifier.get_classification_summary(classified)
    print(f"\nSummary: {summary}")
