"""
Semantic Relationship Detector - Understand connections between pages

This service analyzes the entire document to detect which pages are semantically related:
- Pages sharing same numerical values
- Pages referencing same figures/tables
- Pages with cross-references
- Pages in same topic cluster

This enables smart tranche boundaries and targeted context windows.
"""

from typing import Dict, List, Set, Tuple, Optional
import re
import logging
from collections import defaultdict

from app.config.subject_config import SubjectConfig, SubjectType, FINANCE_CONFIG

logger = logging.getLogger(__name__)


class SemanticRelationshipDetector:
    """Detect semantic relationships between pages in a document"""

    def __init__(self, subject_config: Optional[SubjectConfig] = None):
        self.subject_config = subject_config or FINANCE_CONFIG  # Default to finance for backward compatibility
        self.number_pattern = re.compile(r'\$?\d{1,3}(?:,\d{3})*(?:\.\d+)?')
        self.figure_pattern = re.compile(r'[Ff]igure\s+(\d+\.?\d*)', re.IGNORECASE)
        self.table_pattern = re.compile(r'[Tt]able\s+(\d+\.?\d*)', re.IGNORECASE)
        self.page_ref_pattern = re.compile(r'[Pp]age\s+(\d+)', re.IGNORECASE)
        # Named entity: 2-4 capitalised words (company/project names e.g. "Sour Cactus Tequila")
        self.named_entity_pattern = re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b')
        # Max pages apart for figure-reference links (prevents Figure 2.5 linking page 32 to page 48)
        self.MAX_FIGURE_PROXIMITY = 15

    def analyze_document(self, processed_data: Dict) -> Dict:
        """
        Analyze entire document to build semantic relationship graph

        Returns:
            {
                'page_relationships': {page_num: [related_page_nums]},
                'shared_numbers': {number: [page_nums]},
                'shared_figures': {figure_id: [page_nums]},
                'cross_references': [(from_page, to_page)],
                'topic_clusters': [[page_nums_in_cluster]]
            }
        """
        logger.info("Analyzing document for semantic relationships...")

        pages = processed_data.get('pages', [])

        # Extract data from all pages
        page_data = self._extract_page_data(pages)

        # Build relationships
        relationships = {
            'page_relationships': defaultdict(set),
            'shared_numbers': defaultdict(set),
            'shared_figures': defaultdict(set),
            'cross_references': [],
            'topic_clusters': []
        }

        # 1. Find pages sharing significant numbers
        self._find_shared_numbers(page_data, relationships)

        # 2. Find pages referencing same figures/tables (with proximity constraint)
        self._find_shared_figures(page_data, relationships)

        # 3. Find explicit cross-references
        self._find_cross_references(page_data, relationships)

        # 4. Find pages sharing named entities (company/project names) — strongest signal
        self._find_shared_named_entities(page_data, relationships)

        # 5. Build page relationship graph
        self._build_relationship_graph(relationships)

        # 6. Cluster pages by topic
        self._cluster_by_topic(pages, relationships)

        logger.info(f"Found {len(relationships['cross_references'])} cross-references")
        logger.info(f"Found {len(relationships['topic_clusters'])} topic clusters")

        return relationships

    def _extract_page_data(self, pages: List[Dict]) -> Dict:
        """Extract numbers, figures, text from each page"""
        page_data = {}

        for page in pages:
            page_num = page['page_number']

            # Get all text content (INCLUDING IMAGE OCR TEXT!)
            text_blocks = []
            for block in page.get('content_blocks', []):
                if block['type'] in ['paragraph', 'heading', 'title', 'subtitle', 'list_item']:
                    text_blocks.append(block.get('text', ''))
                elif block['type'] == 'image':
                    # CRITICAL: Also extract from image OCR (tables/figures)
                    ocr_text = block.get('ocr_text', '')
                    if ocr_text:
                        text_blocks.append(ocr_text)

            full_text = ' '.join(text_blocks)

            # Extract numbers
            numbers = self._extract_significant_numbers(full_text)

            # Extract figure/table references
            figures = self.figure_pattern.findall(full_text)
            tables = self.table_pattern.findall(full_text)

            # Extract page references
            page_refs = [int(p) for p in self.page_ref_pattern.findall(full_text)]

            # Check if this page contains a table/figure (from OCR)
            has_table = any(
                block['type'] == 'image' and len(block.get('ocr_text', '')) > 200
                for block in page.get('content_blocks', [])
            )

            # Extract named entities (company/project names)
            named_entities = set(self.named_entity_pattern.findall(full_text))
            # Filter out common non-entity phrases
            stop_phrases = {'The', 'This', 'That', 'These', 'Those', 'When', 'Where',
                            'What', 'Which', 'Who', 'How', 'For', 'With', 'From',
                            'Net Present', 'Cash Flow', 'Internal Rate', 'Free Cash'}
            named_entities = {e for e in named_entities if e not in stop_phrases and len(e) > 6}

            page_data[page_num] = {
                'text': full_text,
                'numbers': numbers,
                'figure_refs': figures,
                'table_refs': tables,
                'page_refs': page_refs,
                'has_table': has_table,
                'named_entities': named_entities,
                'formulas': [
                    block.get('text', '')
                    for block in page.get('content_blocks', [])
                    if block['type'] == 'formula'
                ]
            }

        return page_data

    def _extract_significant_numbers(self, text: str) -> Set[str]:
        """Extract significant numbers based on subject-specific threshold"""
        numbers = set()

        for match in self.number_pattern.finditer(text):
            num_str = match.group()

            # Remove $ and commas for comparison
            clean_num = num_str.replace('$', '').replace(',', '')

            # Only keep significant numbers based on subject threshold
            try:
                value = float(clean_num)
                # Use subject-specific threshold instead of hardcoded 1000
                threshold = self.subject_config.significant_number_threshold
                if value >= threshold or ',' in num_str or any(indicator in num_str for indicator in self.subject_config.number_indicators):
                    numbers.add(num_str)
            except ValueError:
                pass

        return numbers

    def _find_shared_numbers(self, page_data: Dict, relationships: Dict):
        """Find pages that share the same significant numbers"""
        number_to_pages = defaultdict(set)

        for page_num, data in page_data.items():
            for number in data['numbers']:
                number_to_pages[number].add(page_num)

        # Only keep numbers that appear on multiple pages
        for number, pages in number_to_pages.items():
            if len(pages) >= 2:
                relationships['shared_numbers'][number] = pages

                # Create bidirectional relationships
                for page in pages:
                    for other_page in pages:
                        if page != other_page:
                            relationships['page_relationships'][page].add(other_page)

    def _find_shared_figures(self, page_data: Dict, relationships: Dict):
        """Find pages that reference the same figure/table"""
        figure_to_pages = defaultdict(set)

        for page_num, data in page_data.items():
            # Pages that reference figures
            for fig in data['figure_refs']:
                figure_to_pages[f'Figure {fig}'].add(page_num)

            for tab in data['table_refs']:
                figure_to_pages[f'Table {tab}'].add(page_num)

        # Store relationships
        for fig_id, pages in figure_to_pages.items():
            if len(pages) >= 1:
                relationships['shared_figures'][fig_id] = pages

                # Find the page with the actual table/figure
                table_pages = [
                    p for p in pages
                    if page_data[p]['has_table']
                ]

                # Connect reference pages to table pages — only within proximity window
                for ref_page in pages:
                    for table_page in table_pages:
                        if ref_page != table_page and abs(ref_page - table_page) <= self.MAX_FIGURE_PROXIMITY:
                            relationships['page_relationships'][ref_page].add(table_page)

    def _find_cross_references(self, page_data: Dict, relationships: Dict):
        """Find explicit cross-references between pages"""
        for page_num, data in page_data.items():
            for ref_page in data['page_refs']:
                # Don't include self-references
                if ref_page != page_num:
                    relationships['cross_references'].append((page_num, ref_page))
                    relationships['page_relationships'][page_num].add(ref_page)

    def _find_shared_named_entities(self, page_data: Dict, relationships: Dict):
        """
        Find pages sharing named entities (company/project names).
        Named entity co-occurrence is the strongest signal for case study boundaries.
        e.g. 'Sour Cactus Tequila' on pages 25-37 → all those pages form one cluster.
        """
        entity_to_pages = defaultdict(set)

        for page_num, data in page_data.items():
            for entity in data.get('named_entities', set()):
                entity_to_pages[entity].add(page_num)

        for entity, pages in entity_to_pages.items():
            if len(pages) >= 2:
                # Only link pages that are within a contiguous range (gap <= 3 pages)
                sorted_pages = sorted(pages)
                group = [sorted_pages[0]]
                for i in range(1, len(sorted_pages)):
                    if sorted_pages[i] - sorted_pages[i-1] <= 5:
                        group.append(sorted_pages[i])
                    else:
                        # Gap too large — link current group, start new one
                        for p in group:
                            for q in group:
                                if p != q:
                                    relationships['page_relationships'][p].add(q)
                        group = [sorted_pages[i]]
                # Link final group
                for p in group:
                    for q in group:
                        if p != q:
                            relationships['page_relationships'][p].add(q)

        logger.info(f"Named entity clustering: {len(entity_to_pages)} entities found")

    def _build_relationship_graph(self, relationships: Dict):
        """Convert sets to sorted lists for easier use"""
        relationships['page_relationships'] = {
            page: sorted(list(related_pages))
            for page, related_pages in relationships['page_relationships'].items()
        }

    def _cluster_by_topic(self, pages: List[Dict], relationships: Dict):
        """
        Cluster pages into topic groups based on relationships

        Uses connected components algorithm:
        - Pages are connected if they share numbers, figures, or have cross-refs
        - Each connected component = 1 topic cluster
        """
        page_nums = [p['page_number'] for p in pages]
        visited = set()
        clusters = []

        def dfs(page_num, cluster):
            """Depth-first search to find all connected pages"""
            if page_num in visited or page_num not in page_nums:
                return

            visited.add(page_num)
            cluster.append(page_num)

            # Visit all related pages
            for related_page in relationships['page_relationships'].get(page_num, []):
                dfs(related_page, cluster)

        # Find all clusters
        for page_num in page_nums:
            if page_num not in visited:
                cluster = []
                dfs(page_num, cluster)
                if len(cluster) >= 2:  # Only keep clusters with 2+ pages
                    clusters.append(sorted(cluster))

        relationships['topic_clusters'] = clusters

        logger.info(f"Found {len(clusters)} topic clusters:")
        for i, cluster in enumerate(clusters, 1):
            logger.info(f"  Cluster {i}: Pages {cluster[0]}-{cluster[-1]} ({len(cluster)} pages)")

    def get_related_pages(
        self,
        page_num: int,
        relationships: Dict,
        max_distance: int = 1
    ) -> List[int]:
        """
        Get pages related to a given page

        Args:
            page_num: Target page number
            relationships: Relationship graph from analyze_document()
            max_distance: How many hops away to include (1=direct, 2=friends of friends)

        Returns:
            Sorted list of related page numbers
        """
        related = set()
        current_level = {page_num}

        for _ in range(max_distance):
            next_level = set()
            for p in current_level:
                for related_page in relationships['page_relationships'].get(p, []):
                    if related_page != page_num:
                        related.add(related_page)
                        next_level.add(related_page)
            current_level = next_level

        return sorted(list(related))

    def should_split_tranche_here(
        self,
        page_num: int,
        relationships: Dict,
        next_n_pages: int = 10
    ) -> bool:
        """
        Determine if this is a good place to split a tranche

        A page is a good split point if:
        - It has no forward references to next N pages
        - It's not in the middle of a topic cluster

        Args:
            page_num: Page number to check
            relationships: Relationship graph
            next_n_pages: How many pages ahead to check

        Returns:
            True if safe to split after this page
        """
        related_pages = relationships['page_relationships'].get(page_num, [])

        # Check if this page references any of the next N pages
        for related_page in related_pages:
            if page_num < related_page <= page_num + next_n_pages:
                # Has forward reference - don't split here
                return False

        # Check if in middle of topic cluster
        for cluster in relationships['topic_clusters']:
            if page_num in cluster:
                # Don't split in middle of cluster
                if cluster[0] < page_num < cluster[-1]:
                    return False

        return True


if __name__ == "__main__":
    print("SemanticRelationshipDetector module loaded successfully")
    print("This module detects semantic connections between pages")
