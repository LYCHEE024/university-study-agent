"""
LLM-Assisted Semantic Relationship Detector

Uses LLM to understand semantic connections between pages:
- Analyzes page content and purpose
- Identifies which pages discuss related concepts
- Finds answer pages for question/problem pages
- Detects multi-page case studies
"""

from typing import Dict, List, Tuple, Optional
import logging
import asyncio
import json
from collections import defaultdict

from app.services.deepseek_service import DeepSeekService
from app.config.subject_config import SubjectConfig, SubjectType, FINANCE_CONFIG

logger = logging.getLogger(__name__)


class LLMSemanticDetector:
    """Use LLM to detect semantic relationships between pages"""

    def __init__(self, llm_service: DeepSeekService = None, subject_config: Optional[SubjectConfig] = None):
        self.llm_service = llm_service or DeepSeekService()
        self.subject_config = subject_config or FINANCE_CONFIG  # Default to finance for backward compatibility

    async def analyze_document(self, processed_data: Dict) -> Dict:
        """
        Analyze document using LLM to understand page relationships

        Returns:
            {
                'page_relationships': {page_num: {related_page: confidence}},
                'page_types': {page_num: 'question'|'answer'|'explanation'|'mixed'},
                'topic_clusters': [[page_nums_in_cluster]]
            }
        """
        logger.info("🤖 Analyzing document with LLM-assisted semantic detection...")

        pages = processed_data.get('pages', [])

        # Step 1: Classify each page (question, answer, explanation, etc.)
        logger.info("  1️⃣ Classifying page types...")
        page_types = await self._classify_pages(pages)

        # Step 2: Find relationships between pages
        logger.info("  2️⃣ Finding page relationships...")
        page_relationships = await self._find_relationships(pages, page_types)

        # Step 2.5: Add case study name relationships (for long multi-page cases)
        logger.info("  2.5️⃣ Detecting case study name connections...")
        case_study_relationships = self._find_case_study_relationships(pages)
        page_relationships = self._merge_relationships(page_relationships, case_study_relationships)

        # Step 3: Build topic clusters
        logger.info("  3️⃣ Building topic clusters...")
        topic_clusters = self._build_clusters(page_relationships, threshold=0.4)

        relationships = {
            'page_relationships': page_relationships,
            'page_types': page_types,
            'topic_clusters': topic_clusters
        }

        logger.info(f"✅ LLM analysis complete:")
        logger.info(f"  - {len(page_types)} pages classified")
        logger.info(f"  - {sum(len(v) for v in page_relationships.values())} relationships found")
        logger.info(f"  - {len(topic_clusters)} topic clusters")

        return relationships

    async def _classify_pages(self, pages: List[Dict]) -> Dict[int, str]:
        """Classify each page as question, answer, explanation, or mixed"""

        page_types = {}

        # Process pages in batches of 10
        batch_size = 10
        for i in range(0, len(pages), batch_size):
            batch = pages[i:i + batch_size]
            tasks = [self._classify_single_page(page) for page in batch]
            results = await asyncio.gather(*tasks)

            for page, page_type in zip(batch, results):
                page_types[page['page_number']] = page_type

        return page_types

    async def _classify_single_page(self, page: Dict) -> str:
        """Classify a single page"""

        # Extract text from page
        text_blocks = []
        for block in page.get('content_blocks', []):
            if block['type'] in ['paragraph', 'heading', 'title', 'subtitle', 'list_item']:
                text_blocks.append(block.get('text', ''))
            elif block['type'] == 'image':
                ocr_text = block.get('ocr_text', '')
                if ocr_text:
                    text_blocks.append(f"[TABLE/FIGURE: {ocr_text[:200]}...]")

        full_text = ' '.join(text_blocks)[:1500]  # First 1500 chars

        prompt = f"""Analyze this page and classify its TYPE:

Page Content:
{full_text}

Classify as ONE of:
- "question": Page poses problems/questions/scenarios that need solving
- "answer": Page contains answer tables, solutions, or final results
- "explanation": Page explains concepts, theories, or methodology
- "mixed": Page contains both questions and answers

Reply with ONLY the type (question/answer/explanation/mixed):"""

        try:
            response = await self.llm_service.generate_text(prompt, max_tokens=50)
            page_type = response.strip().lower()

            if page_type not in ['question', 'answer', 'explanation', 'mixed']:
                logger.warning(f"Invalid page type '{page_type}', defaulting to 'explanation'")
                page_type = 'explanation'

            return page_type
        except Exception as e:
            logger.error(f"Failed to classify page {page['page_number']}: {e}")
            return 'explanation'

    async def _find_relationships(
        self,
        pages: List[Dict],
        page_types: Dict[int, str]
    ) -> Dict[int, Dict[int, float]]:
        """Find relationships between pages using LLM"""

        relationships = defaultdict(dict)

        # For each page, ask LLM which other pages it's related to
        # Process in batches
        batch_size = 5
        for i in range(0, len(pages), batch_size):
            batch = pages[i:i + batch_size]
            tasks = [
                self._find_related_pages(page, pages, page_types)
                for page in batch
            ]
            results = await asyncio.gather(*tasks)

            for page, related_pages in zip(batch, results):
                page_num = page['page_number']
                for related_page, confidence in related_pages:
                    relationships[page_num][related_page] = confidence
                    # Bidirectional
                    relationships[related_page][page_num] = confidence

        return relationships

    async def _find_related_pages(
        self,
        current_page: Dict,
        all_pages: List[Dict],
        page_types: Dict[int, str]
    ) -> List[Tuple[int, float]]:
        """Find pages related to current page"""

        current_num = current_page['page_number']
        current_type = page_types.get(current_num, 'explanation')

        # Extract current page content
        current_text = self._extract_page_summary(current_page)

        # Build context of nearby pages (±20 pages for long case studies)
        nearby_pages = [
            p for p in all_pages
            if abs(p['page_number'] - current_num) <= 20
            and p['page_number'] != current_num
        ]

        if not nearby_pages:
            return []

        # Build page summaries
        page_summaries = []
        for p in nearby_pages:
            p_num = p['page_number']
            p_type = page_types.get(p_num, 'explanation')
            p_text = self._extract_page_summary(p)
            page_summaries.append(f"Page {p_num} ({p_type}): {p_text[:200]}")

        context = '\n'.join(page_summaries)

        prompt = f"""You are analyzing page relationships in an academic document.

CURRENT PAGE {current_num} ({current_type}):
{current_text[:800]}

NEARBY PAGES:
{context}

Task: Identify which nearby pages are SEMANTICALLY RELATED to page {current_num}.

Pages are related if they:
- Discuss the same problem/scenario
- One contains questions and the other contains answers
- Part of the same multi-page case study
- Reference same concepts/figures

CRITICAL: You MUST reply with ONLY a valid JSON array. NO other text before or after.

Example format:
[{{"page": 25, "confidence": 0.9}}, {{"page": 28, "confidence": 0.7}}]

If no related pages, reply with an empty array:
[]

Your JSON response:"""

        try:
            response = await self.llm_service.generate_text(prompt, max_tokens=500)

            # Clean and parse JSON response
            json_text = response.strip()

            # Remove markdown code blocks if present
            if '```' in json_text:
                parts = json_text.split('```')
                for part in parts:
                    part = part.strip()
                    if part.startswith('json'):
                        part = part[4:].strip()
                    if part.startswith('['):
                        json_text = part
                        break

            # If response is empty or not JSON, return empty list
            if not json_text or not json_text.strip().startswith('['):
                logger.debug(f"Page {current_num}: Non-JSON response: {response[:100]}")
                return []

            related = json.loads(json_text)

            return [(r['page'], r['confidence']) for r in related if 'page' in r and 'confidence' in r]

        except json.JSONDecodeError as e:
            logger.debug(f"Page {current_num}: Failed to parse JSON - {e}")
            logger.debug(f"Response was: {response[:200]}")
            return []
        except Exception as e:
            logger.error(f"Failed to find relationships for page {current_num}: {e}")
            return []

    def _extract_page_summary(self, page: Dict) -> str:
        """Extract text summary from page"""
        text_blocks = []

        for block in page.get('content_blocks', []):
            if block['type'] in ['paragraph', 'heading', 'title', 'subtitle']:
                text_blocks.append(block.get('text', ''))
            elif block['type'] == 'image':
                ocr_text = block.get('ocr_text', '')
                if len(ocr_text) > 100:
                    text_blocks.append(f"[TABLE: {ocr_text[:150]}...]")

        return ' '.join(text_blocks)

    def _find_case_study_relationships(self, pages: List[Dict]) -> Dict[int, Dict[int, float]]:
        """
        Find relationships based on shared case study names

        This helps connect pages in long multi-page case studies (like Sour Cactus)
        that may be beyond the ±20 page window
        """
        relationships = defaultdict(dict)

        # Extract case study indicators from each page
        page_case_studies = {}
        for page in pages:
            page_num = page['page_number']
            text = self._extract_page_summary(page)

            # Look for common case study patterns:
            # - Proper names (capitalized multi-word phrases)
            # - "Case:", "Example:", "Scenario:" followed by a name
            # - Company names that appear multiple times
            case_indicators = self._extract_case_study_names(text)
            if case_indicators:
                page_case_studies[page_num] = case_indicators

        # Connect pages that share case study names
        page_nums = list(page_case_studies.keys())
        for i, page1 in enumerate(page_nums):
            for page2 in page_nums[i+1:]:
                # Find common case study names
                common = page_case_studies[page1].intersection(page_case_studies[page2])
                if common:
                    # High confidence (0.8) for exact name matches
                    confidence = 0.8
                    relationships[page1][page2] = confidence
                    relationships[page2][page1] = confidence

        if relationships:
            total_connections = sum(len(v) for v in relationships.values())
            logger.info(f"  Found {total_connections} case study name connections")

        return relationships

    def _extract_case_study_names(self, text: str) -> set:
        """
        Extract case study/company names from text

        Returns set of normalized case study identifiers
        """
        import re

        indicators = set()

        # Pattern 1: "Case:" or "Example:" followed by name
        case_pattern = r'(?:Case|Example|Scenario|Problem):\s*([A-Z][a-zA-Z\s&]+?)(?:\s*[-—]|\s*\n|\.)'
        matches = re.findall(case_pattern, text)
        for match in matches:
            name = match.strip()
            if len(name) > 5 and len(name.split()) <= 5:  # Reasonable name length
                indicators.add(name.lower())

        # Pattern 2: Capitalized multi-word phrases (potential company/case names)
        # Look for 2-4 consecutive capitalized words
        proper_name_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b'
        matches = re.findall(proper_name_pattern, text)

        # Filter to common case study names (use subject-specific keywords)
        entity_keywords = self.subject_config.entity_keywords

        for match in matches:
            name = match.strip()
            # Include if it contains entity keywords or appears substantive
            if any(keyword in name for keyword in entity_keywords) or len(name.split()) >= 2:
                # Avoid common non-case-study phrases
                if name not in ['Figure', 'Table', 'Lecture', 'Chapter', 'Section',
                               'Applied Corporate', 'Corporate Finance', 'Free Cash']:
                    indicators.add(name.lower())

        return indicators

    def _merge_relationships(
        self,
        relationships1: Dict[int, Dict[int, float]],
        relationships2: Dict[int, Dict[int, float]]
    ) -> Dict[int, Dict[int, float]]:
        """
        Merge two relationship dictionaries, taking max confidence for duplicates
        """
        merged = defaultdict(dict)

        # Add all from relationships1
        for page, related in relationships1.items():
            for related_page, confidence in related.items():
                merged[page][related_page] = confidence

        # Add from relationships2, taking max confidence if duplicate
        for page, related in relationships2.items():
            for related_page, confidence in related.items():
                existing_confidence = merged[page].get(related_page, 0)
                merged[page][related_page] = max(existing_confidence, confidence)

        return merged

    def _build_clusters(
        self,
        page_relationships: Dict[int, Dict[int, float]],
        threshold: float
    ) -> List[List[int]]:
        """Build topic clusters using connected components"""

        # Build adjacency list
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
    print("LLMSemanticDetector module loaded successfully")
    print("Uses LLM to understand semantic relationships between pages")
