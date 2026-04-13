"""
Hybrid Semantic Relationship Detector - Multi-signal approach

Combines multiple signals to detect page relationships:
1. Shared numbers/figures (30%)
2. Embedding similarity (30%)
3. Sequential dependency (20%)
4. Explicit references (20%)
"""

from typing import Dict, List, Set, Tuple
import re
import logging
from collections import defaultdict
import numpy as np

logger = logging.getLogger(__name__)


class HybridSemanticDetector:
    """Hybrid detector using multiple signals to find page relationships"""

    def __init__(self, embedding_model=None):
        """
        Initialize hybrid detector

        Args:
            embedding_model: Sentence transformer model for embeddings
        """
        self.embedding_model = embedding_model
        self.number_pattern = re.compile(r'\$?\d{1,3}(?:,\d{3})*(?:\.\d+)?')
        self.figure_pattern = re.compile(r'[Ff]igure\s+(\d+\.?\d*)', re.IGNORECASE)
        self.table_pattern = re.compile(r'[Tt]able\s+(\d+\.?\d*)', re.IGNORECASE)
        self.page_ref_pattern = re.compile(r'[Pp]age\s+(\d+)', re.IGNORECASE)

        # Continuation markers
        self.continuation_markers = [
            'continued', 'cont.', 'part 1', 'part 2', 'part 3',
            '(1)', '(2)', '(3)', 'to be continued', '...'
        ]

    def analyze_document(self, processed_data: Dict) -> Dict:
        """
        Analyze document using HYBRID approach

        Returns relationship graph with confidence scores
        """
        logger.info("🔬 Analyzing document with HYBRID multi-signal approach...")

        pages = processed_data.get('pages', [])

        # Extract features from all pages
        page_features = self._extract_all_features(pages)

        # Build relationships using multiple signals
        relationships = {
            'page_relationships': defaultdict(dict),  # {page: {related_page: confidence}}
            'shared_numbers': defaultdict(set),
            'shared_figures': defaultdict(set),
            'embedding_clusters': [],
            'sequential_chains': [],
            'topic_clusters': []
        }

        logger.info("📊 Computing relationship signals...")

        # Signal 1: Shared numbers (30% weight)
        logger.info("  1️⃣ Analyzing shared numbers...")
        number_relationships = self._compute_number_relationships(page_features)

        # Signal 2: Embedding similarity (30% weight)
        logger.info("  2️⃣ Computing embedding similarities...")
        embedding_relationships = self._compute_embedding_relationships(page_features)

        # Signal 3: Sequential dependency (20% weight)
        logger.info("  3️⃣ Detecting sequential dependencies...")
        sequential_relationships = self._compute_sequential_relationships(page_features)

        # Signal 4: Explicit references (20% weight)
        logger.info("  4️⃣ Finding explicit references...")
        explicit_relationships = self._compute_explicit_relationships(page_features)

        # Combine all signals with weights
        logger.info("🔗 Combining signals into unified relationship graph...")
        self._combine_relationships(
            relationships,
            number_relationships,
            embedding_relationships,
            sequential_relationships,
            explicit_relationships,
            weights={'number': 0.3, 'embedding': 0.3, 'sequential': 0.2, 'explicit': 0.2}
        )

        # Build topic clusters from combined relationships
        logger.info("📦 Clustering pages by topic...")
        relationships['topic_clusters'] = self._build_topic_clusters(
            relationships['page_relationships'],
            threshold=0.4  # Min confidence to be in same cluster
        )

        logger.info(f"✅ Hybrid analysis complete:")
        logger.info(f"  - {len(relationships['shared_numbers'])} number groups")
        logger.info(f"  - {sum(len(v) for v in relationships['page_relationships'].values())} total relationships")
        logger.info(f"  - {len(relationships['topic_clusters'])} topic clusters")

        return relationships

    def _extract_all_features(self, pages: List[Dict]) -> Dict:
        """Extract all features needed for relationship detection"""
        logger.info("📝 Extracting features from all pages...")

        features = {}

        for page in pages:
            page_num = page['page_number']

            # Extract text (including OCR from images)
            text_blocks = []
            has_large_table = False

            for block in page.get('content_blocks', []):
                if block['type'] in ['paragraph', 'heading', 'title', 'subtitle', 'list_item']:
                    text_blocks.append(block.get('text', ''))
                elif block['type'] == 'image':
                    ocr = block.get('ocr_text', '')
                    if ocr:
                        text_blocks.append(ocr)
                        if len(ocr) > 200:  # Likely a table
                            has_large_table = True

            full_text = ' '.join(text_blocks)

            # Extract numbers
            numbers = self._extract_significant_numbers(full_text)

            # Extract figure/table references
            figures = set(self.figure_pattern.findall(full_text))
            tables = set(self.table_pattern.findall(full_text))

            # Extract page references
            page_refs = [int(p) for p in self.page_ref_pattern.findall(full_text)]

            # Check for continuation markers
            is_continuation = any(
                marker.lower() in full_text.lower()
                for marker in self.continuation_markers
            )

            # Check if page ends incompletely
            ends_incomplete = full_text.strip().endswith(('...', 'continued', ':'))

            # Compute embedding if model available
            embedding = None
            if self.embedding_model and full_text.strip():
                try:
                    # Use first 500 chars for embedding (faster, still captures topic)
                    sample_text = full_text[:500]
                    embedding = self.embedding_model.encode(sample_text, convert_to_numpy=True)
                except Exception as e:
                    logger.warning(f"Failed to compute embedding for page {page_num}: {e}")

            features[page_num] = {
                'text': full_text,
                'numbers': numbers,
                'figures': figures,
                'tables': tables,
                'page_refs': page_refs,
                'has_large_table': has_large_table,
                'is_continuation': is_continuation,
                'ends_incomplete': ends_incomplete,
                'embedding': embedding,
                'text_length': len(full_text)
            }

        logger.info(f"✅ Extracted features from {len(features)} pages")
        return features

    def _extract_significant_numbers(self, text: str) -> Set[str]:
        """Extract significant numbers (>$1000 or with commas)"""
        numbers = set()

        for match in self.number_pattern.finditer(text):
            num_str = match.group()
            clean_num = num_str.replace('$', '').replace(',', '')

            try:
                value = float(clean_num)
                if value >= 1000 or ',' in num_str or '$' in num_str:
                    numbers.add(num_str)
            except ValueError:
                pass

        return numbers

    def _compute_number_relationships(self, page_features: Dict) -> Dict:
        """Compute relationships based on shared numbers"""
        relationships = defaultdict(dict)
        number_to_pages = defaultdict(set)

        # Build number → pages mapping
        for page_num, features in page_features.items():
            for number in features['numbers']:
                number_to_pages[number].add(page_num)

        # Create relationships
        for number, pages in number_to_pages.items():
            if len(pages) >= 2:
                pages_list = list(pages)
                for i, page1 in enumerate(pages_list):
                    for page2 in pages_list[i+1:]:
                        # Confidence based on how many numbers are shared
                        relationships[page1][page2] = relationships[page1].get(page2, 0) + 0.2
                        relationships[page2][page1] = relationships[page2].get(page1, 0) + 0.2

        return relationships

    def _compute_embedding_relationships(self, page_features: Dict) -> Dict:
        """Compute relationships based on embedding similarity"""
        relationships = defaultdict(dict)

        if not self.embedding_model:
            logger.warning("No embedding model provided, skipping embedding similarity")
            return relationships

        # Get all pages with embeddings
        pages_with_embeddings = {
            page_num: features['embedding']
            for page_num, features in page_features.items()
            if features['embedding'] is not None
        }

        if not pages_with_embeddings:
            return relationships

        # Compute pairwise cosine similarities
        page_nums = list(pages_with_embeddings.keys())

        for i, page1 in enumerate(page_nums):
            for page2 in page_nums[i+1:]:
                emb1 = pages_with_embeddings[page1]
                emb2 = pages_with_embeddings[page2]

                # Cosine similarity
                similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

                # Only keep if similarity > threshold
                if similarity > 0.5:  # Moderate similarity
                    relationships[page1][page2] = similarity
                    relationships[page2][page1] = similarity

        return relationships

    def _compute_sequential_relationships(self, page_features: Dict) -> Dict:
        """Compute relationships based on sequential dependencies"""
        relationships = defaultdict(dict)

        page_nums = sorted(page_features.keys())

        for i, page_num in enumerate(page_nums):
            features = page_features[page_num]

            # Strong relationship with next page if current page is incomplete
            if features['ends_incomplete'] and i + 1 < len(page_nums):
                next_page = page_nums[i + 1]
                relationships[page_num][next_page] = 0.9
                relationships[next_page][page_num] = 0.9

            # Moderate relationship with adjacent pages
            if i + 1 < len(page_nums):
                next_page = page_nums[i + 1]
                relationships[page_num][next_page] = max(
                    relationships[page_num].get(next_page, 0), 0.3
                )
                relationships[next_page][page_num] = max(
                    relationships[next_page].get(page_num, 0), 0.3
                )

            # If page is marked as continuation, strong link to previous
            if features['is_continuation'] and i > 0:
                prev_page = page_nums[i - 1]
                relationships[page_num][prev_page] = 0.9
                relationships[prev_page][page_num] = 0.9

        return relationships

    def _compute_explicit_relationships(self, page_features: Dict) -> Dict:
        """Compute relationships based on explicit references"""
        relationships = defaultdict(dict)

        for page_num, features in page_features.items():
            # Page references
            for ref_page in features['page_refs']:
                if ref_page in page_features and ref_page != page_num:
                    relationships[page_num][ref_page] = 1.0  # Strong confidence

            # Figure/table references - link to pages with tables
            if features['figures'] or features['tables']:
                for other_page, other_features in page_features.items():
                    if other_page != page_num and other_features['has_large_table']:
                        # Moderate confidence
                        relationships[page_num][other_page] = max(
                            relationships[page_num].get(other_page, 0), 0.5
                        )

        return relationships

    def _combine_relationships(
        self,
        relationships: Dict,
        number_rels: Dict,
        embedding_rels: Dict,
        sequential_rels: Dict,
        explicit_rels: Dict,
        weights: Dict
    ):
        """Combine all relationship signals with weights"""

        all_pages = set()
        for rels in [number_rels, embedding_rels, sequential_rels, explicit_rels]:
            all_pages.update(rels.keys())

        for page1 in all_pages:
            for page2 in all_pages:
                if page1 >= page2:
                    continue

                # Weighted sum of all signals
                score = (
                    weights['number'] * number_rels.get(page1, {}).get(page2, 0) +
                    weights['embedding'] * embedding_rels.get(page1, {}).get(page2, 0) +
                    weights['sequential'] * sequential_rels.get(page1, {}).get(page2, 0) +
                    weights['explicit'] * explicit_rels.get(page1, {}).get(page2, 0)
                )

                if score > 0.3:  # Minimum threshold
                    relationships['page_relationships'][page1][page2] = score
                    relationships['page_relationships'][page2][page1] = score

    def _build_topic_clusters(self, page_relationships: Dict, threshold: float) -> List[List[int]]:
        """Build topic clusters using connected components"""

        # Build adjacency list with threshold
        adjacency = defaultdict(set)
        for page1, related in page_relationships.items():
            for page2, confidence in related.items():
                if confidence >= threshold:
                    adjacency[page1].add(page2)
                    adjacency[page2].add(page1)

        # Find connected components (DFS)
        visited = set()
        clusters = []

        def dfs(node, cluster):
            visited.add(node)
            cluster.append(node)
            for neighbor in adjacency[node]:
                if neighbor not in visited:
                    dfs(neighbor, cluster)

        for page in adjacency:
            if page not in visited:
                cluster = []
                dfs(page, cluster)
                if len(cluster) >= 2:
                    clusters.append(sorted(cluster))

        return sorted(clusters, key=lambda c: c[0])

    def get_related_pages(
        self,
        page_num: int,
        relationships: Dict,
        min_confidence: float = 0.4
    ) -> List[Tuple[int, float]]:
        """
        Get pages related to given page with confidence scores

        Returns:
            List of (page_number, confidence) tuples, sorted by confidence
        """
        related = relationships['page_relationships'].get(page_num, {})

        # Filter by confidence and sort
        filtered = [
            (p, conf) for p, conf in related.items()
            if conf >= min_confidence
        ]

        return sorted(filtered, key=lambda x: x[1], reverse=True)


if __name__ == "__main__":
    print("HybridSemanticDetector module loaded successfully")
    print("Uses multi-signal approach: numbers + embeddings + sequential + explicit")
