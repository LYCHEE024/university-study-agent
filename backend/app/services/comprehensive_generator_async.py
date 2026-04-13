"""
Async Comprehensive Generator - Parallel page processing for faster generation

This async version processes multiple pages in parallel using asyncio.gather()
to dramatically reduce generation time.

Performance:
- Sequential: 30 pages × 60s = 30 minutes
- Parallel (batch=10): 3 batches × 60s = 3 minutes (10× faster!)
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import logging
from app.services.content_classifier import ContentClassifier
from app.services.content_chunker import ContentChunker
from app.services.llm_semantic_detector import LLMSemanticDetector
from app.utils.markdown_stripper import strip_markdown_formatting
from app.validators.quality_validator import validate_quality
from app.validators.accuracy_validator import validate_accuracy
from app.services.retry_handler import RetryHandler
from app.services.human_review_handler import HumanReviewHandler, ReviewDecision
from app.config.validation_config import STRICT_CONFIG

logger = logging.getLogger(__name__)


class AsyncComprehensiveGenerator:
    """Async generator with parallel batch processing"""

    def __init__(self, llm_service, image_descriptor, rag_service=None, max_concurrent=10, subject_config=None):
        """
        Initialize async generator

        Args:
            llm_service: LLM service with async support (DeepSeekService)
            image_descriptor: ImageDescriptor service
            rag_service: Optional RAG service
            max_concurrent: Maximum pages to process in parallel (default: 10)
            subject_config: Optional subject configuration for validation
        """
        self.llm = llm_service
        self.image_descriptor = image_descriptor
        self.rag_service = rag_service
        self.content_classifier = ContentClassifier()
        self.content_chunker = ContentChunker(max_tokens=90000)
        self.semantic_detector = LLMSemanticDetector(llm_service)
        self.max_concurrent = max_concurrent
        self.page_classifications = {}  # Store page type classifications
        self.subject_config = subject_config  # For validation

        # Initialize validation handlers
        self.retry_handler = RetryHandler(max_retries=STRICT_CONFIG.max_retries)
        self.human_review_handler = HumanReviewHandler(
            interactive=STRICT_CONFIG.human_review_on_warnings
        )

        logger.info(f"AsyncComprehensiveGenerator initialized with max_concurrent={max_concurrent}")
        logger.info(f"Validation enabled: STRICT mode with max_retries={STRICT_CONFIG.max_retries}")

    def _get_cluster_pages(self, page_num: int, context: Dict) -> Optional[List[int]]:
        """
        Get list of pages in the same semantic cluster as the current page

        Args:
            page_num: Current page number
            context: Context dict containing 'case_study_groups'

        Returns:
            List of page numbers in the same cluster, or None if page is not in a cluster
        """
        case_study_groups = context.get('case_study_groups', [])

        for start_page, end_page, title in case_study_groups:
            if start_page <= page_num <= end_page:
                # Found the cluster containing this page
                return list(range(start_page, end_page + 1))

        # Page is not in any cluster
        return None

    async def _generate_page_explanation_async(
        self,
        page_map: Dict,
        processed_data: Dict,
        context: Dict
    ) -> Optional[Dict]:
        """
        Generate comprehensive explanation for a single page (ASYNC)

        This is the async version of _generate_page_explanation
        """
        page_num = page_map['page_number']
        logger.debug(f"Async generating explanation for page {page_num}")

        # Check if this page belongs to a case study
        case_study_info = self._find_case_study_for_page(
            page_num, context.get('case_study_groups', [])
        )

        # Find the processed page data
        processed_page = next(
            (p for p in processed_data['pages'] if p['page_number'] == page_num),
            None
        )

        if not processed_page:
            logger.error(f"Could not find processed data for page {page_num}")
            return None

        # Classify content blocks to filter out metadata
        classified_blocks = self.content_classifier.classify_content_blocks(
            processed_page['content_blocks'],
            page_number=page_num
        )

        # Filter to academic blocks only
        academic_blocks = self.content_classifier.get_academic_blocks_only(classified_blocks)

        # SKIP pages with zero academic content
        if not academic_blocks:
            logger.info(f"Page {page_num}: SKIPPED - No academic content")
            return None

        # Dynamic context window based on LLM classification
        # Question pages need to see forward (for answers), answer pages see backward (for questions)
        page_type = self.page_classifications.get(page_num, 'mixed')
        start_page, end_page = self._determine_context_window(
            page_num, page_type, len(processed_data['pages'])
        )

        logger.info(
            f"Page {page_num} ({page_type}): Context window pages {start_page}-{end_page}"
        )

        case_study_context = self._extract_case_study_context(
            processed_data, start_page, end_page, f"Context for {page_type} page"
        )

        # Check if chunking needed
        base_prompt_tokens = 1500
        needs_chunking = self.content_chunker.should_chunk(academic_blocks, base_prompt_tokens)

        if needs_chunking:
            logger.info(f"Page {page_num}: Content requires chunking")
            explanation_text = await self._generate_chunked_explanation_async(
                page_map, academic_blocks, context, base_prompt_tokens, case_study_context
            )
        else:
            # Create filtered processed_page
            processed_page_filtered = processed_page.copy()
            processed_page_filtered['content_blocks'] = academic_blocks

            # Build prompt
            prompt = self._build_page_explanation_prompt(
                page_map, processed_page_filtered, context, case_study_context
            )

            # Generate explanation ASYNC (QUALITY-DRIVEN: max allowed by DeepSeek)
            logger.debug(f"Calling async LLM for page {page_num}")
            explanation_text = await self.llm.generate_text_async(
                prompt=prompt,
                temperature=0.4,
                max_tokens=8192  # DeepSeek max limit
            )

        # Process images
        image_descriptions = []
        for block in academic_blocks:
            if block['type'] == 'image':
                desc = self.image_descriptor.describe_image(
                    image_data=block.get('image_data'),
                    ocr_text=block.get('ocr_text', ''),
                    context_before=block.get('context_before', ''),
                    context_after=block.get('context_after', ''),
                    page_number=page_num
                )
                image_descriptions.append(desc)

        # Extract formulas
        formulas = [
            block for block in academic_blocks
            if block['type'] == 'formula'
        ]

        # Extract technical terms
        all_terms = set()
        for block in page_map['blocks']:
            all_terms.update(block.get('technical_terms', []))

        # **CRITICAL: Strip ALL markdown formatting before returning**
        explanation_text = strip_markdown_formatting(explanation_text)
        logger.info(f"Page {page_num}: Markdown stripped from generated content")

        return {
            'page_number': page_num,
            'title': page_map['title'],
            'content': explanation_text,
            'images': image_descriptions,
            'formulas': formulas,
            'technical_terms': list(all_terms),
            'word_count': len(explanation_text.split()),
            'case_study_info': case_study_info  # Store case study metadata
        }

    async def _generate_and_validate_page_async(
        self,
        page_map: Dict,
        processed_data: Dict,
        context: Dict,
        all_source_pages: List[Dict]
    ) -> Optional[Dict]:
        """
        Generate page with validation and retry logic

        This wraps _generate_page_explanation_async with:
        1. Quality validation
        2. Accuracy validation
        3. Retry on errors
        4. Human review on warnings

        Args:
            page_map: Page map for this page
            processed_data: Full processed data
            context: Generation context
            all_source_pages: All source pages for accuracy validation

        Returns:
            Validated page dict, or None if generation failed
        """
        page_num = page_map['page_number']

        # Find source page for this page
        source_page = next(
            (p for p in all_source_pages if p['page_number'] == page_num),
            None
        )

        # Generate page (initial attempt)
        page = await self._generate_page_explanation_async(
            page_map, processed_data, context
        )

        if not page:
            # Page was skipped (no academic content)
            return None

        # VALIDATION LOOP (max 2 retries)
        max_attempts = self.retry_handler.max_retries + 1  # Initial + retries
        for attempt in range(max_attempts):
            # Extract cluster information for forward-reference validation
            cluster_pages = self._get_cluster_pages(page_num, context)
            logger.info(f"[CLUSTER-DEBUG] Extracted cluster_pages for page {page_num}: {cluster_pages}")

            # Run quality validation
            quality_result = validate_quality(
                page=page,
                current_page_number=page_num,
                source_page=source_page,
                subject_config=self.subject_config,
                cluster_pages=cluster_pages  # Pass cluster information
            )

            # Run accuracy validation
            previous_pages = context.get('previous_pages', [])
            accuracy_result = validate_accuracy(
                page=page,
                current_page_number=page_num,
                source_page=source_page,
                previous_pages=previous_pages,
                all_source_pages=all_source_pages,
                subject_config=self.subject_config
            )

            # Check for errors
            has_errors = quality_result.has_errors or accuracy_result.has_errors

            if has_errors:
                # Combine error results
                combined_result = quality_result
                combined_result.merge(accuracy_result)

                logger.warning(
                    f"Page {page_num}: Validation FAILED with {len(combined_result.errors)} errors"
                )

                # Try to retry
                if self.retry_handler.should_retry(page_num, combined_result):
                    logger.info(f"Page {page_num}: Attempting retry {attempt + 1}/{max_attempts}")

                    # Regenerate with enhanced prompt
                    regenerated_page = await self.retry_handler.retry_page_generation_async(
                        page_number=page_num,
                        validation_result=combined_result,
                        generator=self,
                        page_map=page_map,
                        processed_data=processed_data,
                        context=context,
                        original_page=page
                    )

                    if regenerated_page:
                        page = regenerated_page
                        # Continue to next validation iteration
                        continue
                    else:
                        logger.error(f"Page {page_num}: Retry failed, accepting page with errors")
                        break
                else:
                    logger.error(f"Page {page_num}: Max retries reached, accepting page with errors")
                    break

            # Check for warnings (no errors)
            has_warnings = quality_result.has_warnings or accuracy_result.has_warnings

            if has_warnings:
                # Combine warning results
                combined_result = quality_result
                combined_result.merge(accuracy_result)

                logger.warning(
                    f"Page {page_num}: Validation passed with {len(combined_result.warnings)} warnings"
                )

                # Human review if enabled
                if STRICT_CONFIG.human_review_on_warnings:
                    decision = self.human_review_handler.review_warnings(
                        page=page,
                        validation_result=combined_result,
                        page_number=page_num
                    )

                    if decision == ReviewDecision.REJECT:
                        # User rejected, regenerate
                        logger.info(f"Page {page_num}: User rejected, regenerating...")

                        regenerated_page = await self.retry_handler.retry_page_generation_async(
                            page_number=page_num,
                            validation_result=combined_result,
                            generator=self,
                            page_map=page_map,
                            processed_data=processed_data,
                            context=context,
                            original_page=page
                        )

                        if regenerated_page:
                            page = regenerated_page
                            # Continue to next validation iteration
                            continue
                        else:
                            logger.error(f"Page {page_num}: Regeneration failed, using original")
                            break

                    elif decision == ReviewDecision.EDIT:
                        # User wants to manually edit
                        logger.info(f"Page {page_num}: User editing manually...")
                        page = self.human_review_handler.manual_edit(page)
                        break

                    elif decision == ReviewDecision.SKIP:
                        # User wants to skip this page
                        logger.info(f"Page {page_num}: User skipped page")
                        return None

                    else:  # APPROVE
                        logger.info(f"Page {page_num}: User approved with warnings")
                        break
                else:
                    # Auto-approve warnings in non-interactive mode
                    logger.info(f"Page {page_num}: Auto-approved with warnings (non-interactive)")
                    break

            else:
                # No errors, no warnings - validation passed
                logger.info(f"Page {page_num}: Validation PASSED ✅")
                break

        # Add validation metadata to page
        page['validation'] = {
            'quality_passed': not quality_result.has_errors,
            'accuracy_passed': not accuracy_result.has_errors,
            'warnings_count': len(quality_result.warnings) + len(accuracy_result.warnings),
            'errors_count': len(quality_result.errors) + len(accuracy_result.errors),
            'retry_count': self.retry_handler.retry_count.get(page_num, 0)
        }

        return page


    def _determine_context_window(
        self,
        page_num: int,
        page_type: str,
        total_pages: int
    ) -> tuple:
        """
        Determine dynamic context window based on page classification

        Args:
            page_num: Current page number
            page_type: LLM classification (question, answer, explanation, mixed)
            total_pages: Total number of pages in document

        Returns:
            (start_page, end_page) tuple
        """
        if page_type == 'question':
            # Questions need to see FORWARD for answers
            start = max(1, page_num - 3)
            end = min(total_pages, page_num + 10)
        elif page_type == 'answer':
            # Answer tables need to see BACKWARD for questions
            start = max(1, page_num - 10)
            end = min(total_pages, page_num + 3)
        elif page_type == 'explanation':
            # Explanations use smaller window
            start = max(1, page_num - 5)
            end = min(total_pages, page_num + 5)
        else:  # mixed or unknown
            # Default medium window
            start = max(1, page_num - 7)
            end = min(total_pages, page_num + 7)

        return (start, end)

    async def _classify_all_pages_async(self, processed_data: Dict):
        """
        Classify all pages using LLM semantic detector (one-time operation)

        Stores results in self.page_classifications for use during generation
        """
        pages = processed_data.get('pages', [])

        # Run LLM classification in parallel
        tasks = [self.semantic_detector._classify_single_page(page) for page in pages]
        classifications = await asyncio.gather(*tasks)

        # Store in dict for fast lookup
        for page, classification in zip(pages, classifications):
            page_num = page['page_number']
            self.page_classifications[page_num] = classification

        # Log statistics
        stats = {}
        for classification in self.page_classifications.values():
            stats[classification] = stats.get(classification, 0) + 1

        logger.info(f"Classification stats: {stats}")

    def _find_case_study_for_page(self, page_num: int, case_study_groups: List) -> Optional[tuple]:
        """Find which case study group a page belongs to"""
        for start, end, title in case_study_groups:
            if start <= page_num <= end:
                return (start, end, title)
        return None

    def _extract_case_study_context(
        self,
        processed_data: Dict,
        start_page: int,
        end_page: int,
        title: str,
        current_page: int = None
    ) -> Dict:
        """
        Extract content from case study for context

        CRITICAL: Only includes pages UP TO current_page to prevent forward-referencing
        (e.g., when explaining Figure 2.5 on page 32, don't include Figure 2.6 from page 34)
        """
        # If current_page provided, limit end_page to prevent forward-referencing
        if current_page is not None:
            end_page = min(end_page, current_page)

        case_study_pages = [
            page for page in processed_data['pages']
            if start_page <= page['page_number'] <= end_page
        ]

        # Combine all text, table, and image data from all case study pages
        all_text_blocks = []
        for page in case_study_pages:
            for block in page.get('content_blocks', []):
                if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']:
                    text = block.get('text', '').strip()
                    if text:
                        all_text_blocks.append(f"[Page {page['page_number']}] {text}")
                elif block['type'] == 'table':
                    markdown = block.get('markdown', '').strip()
                    if markdown:
                        all_text_blocks.append(f"[Page {page['page_number']} - Table]\n{markdown}")
                elif block['type'] == 'image':
                    ocr = block.get('ocr_text', '').strip()
                    if ocr:
                        all_text_blocks.append(f"[Page {page['page_number']} - Figure OCR]\n{ocr}")

        return {
            'start_page': start_page,
            'end_page': end_page,
            'title': title,
            'full_context': '\n\n'.join(all_text_blocks)
        }

    async def _generate_chunked_explanation_async(
        self,
        page_map: Dict,
        academic_blocks: List[Dict],
        context: Dict,
        base_prompt_tokens: int,
        case_study_context: Optional[Dict] = None
    ) -> str:
        """Generate explanation for page by chunking content blocks (ASYNC)"""
        page_num = page_map['page_number']

        # Chunk the blocks
        chunks = self.content_chunker.chunk_blocks(
            academic_blocks,
            page_number=page_num,
            base_prompt_tokens=base_prompt_tokens
        )

        logger.info(f"Page {page_num}: Processing {len(chunks)} chunk(s) in parallel")

        # Generate explanation for each chunk IN PARALLEL
        tasks = []
        for chunk in chunks:
            chunk_prompt = self._build_chunk_explanation_prompt(
                page_map, chunk['blocks'], context, chunk['chunk_index'], chunk['total_chunks'], case_study_context
            )

            task = self.llm.generate_text_async(
                prompt=chunk_prompt,
                temperature=0.4,
                max_tokens=8192  # DeepSeek max limit
            )
            tasks.append(task)

        # Execute all chunks in parallel
        chunk_explanations = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out errors
        valid_explanations = [
            exp for exp in chunk_explanations
            if isinstance(exp, str)
        ]

        if len(valid_explanations) < len(chunks):
            logger.warning(
                f"Page {page_num}: {len(chunks) - len(valid_explanations)} chunks failed"
            )

        # Combine explanations
        if len(valid_explanations) == 1:
            combined_explanation = valid_explanations[0]
        else:
            combined_explanation = "\n\n".join([
                f"### Part {i+1}/{len(valid_explanations)}\n\n{exp}"
                for i, exp in enumerate(valid_explanations)
            ])

        return combined_explanation

    async def generate_pages_batch_async(
        self,
        page_maps: List[Dict],
        processed_data: Dict,
        context: Dict
    ) -> List[Dict]:
        """
        Generate explanations for MULTIPLE pages in parallel WITH VALIDATION

        This is the key optimization: process N pages simultaneously
        Now includes validation and retry logic for each page
        """
        # Classify pages if not already done (one-time operation)
        if not self.page_classifications:
            logger.info("🔍 Running LLM-based page classification (one-time, ~22s for 65 pages)...")
            await self._classify_all_pages_async(processed_data)
            logger.info(f"✅ Classification complete: {len(self.page_classifications)} pages classified")

        logger.info(f"Processing batch of {len(page_maps)} pages in parallel WITH VALIDATION")

        # Get all source pages for accuracy validation
        all_source_pages = processed_data.get('pages', [])

        # Create async tasks for all pages in batch (with validation)
        tasks = []
        for page_map in page_maps:
            task = self._generate_and_validate_page_async(
                page_map, processed_data, context, all_source_pages
            )
            tasks.append(task)

        # Execute all pages in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out None and errors
        valid_results = []
        for i, result in enumerate(results):
            if isinstance(result, dict):
                valid_results.append(result)
            elif isinstance(result, Exception):
                logger.error(f"Page {page_maps[i]['page_number']} failed: {str(result)}")
            # else: None (skipped page)

        logger.info(
            f"Batch complete: {len(valid_results)} pages generated "
            f"({len([r for r in results if r is None])} skipped, "
            f"{len([r for r in results if isinstance(r, Exception)])} failed)"
        )

        return valid_results

    def _build_page_explanation_prompt(
        self,
        page_map: Dict,
        processed_page: Dict,
        context: Dict,
        case_study_context: Optional[Dict] = None
    ) -> str:
        """Build detailed prompt for page explanation (same as sync version)"""
        # Get all text content
        text_blocks = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image info (INCLUDE FULL OCR TEXT for tables/figures)
        image_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'image':
                ocr = block.get('ocr_text', 'No text')
                # Include FULL OCR text for tables - they need complete data
                if len(ocr) > 100:  # Likely a table/detailed figure
                    image_info.append(f"[Image/Table with FULL DATA:\n{ocr}\n]")
                else:
                    image_info.append(f"[Image with OCR text: {ocr}]")

        # Get formula info
        formula_info = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] == 'formula'
        ]

        # Get table info (INCLUDE FULL TABLE DATA)
        table_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'table':
                markdown = block.get('markdown', '')
                if markdown:
                    table_info.append(f"[Table with {block.get('rows', 0)} rows × {block.get('columns', 0)} columns:\n{markdown}\n]")

        # Build context from previous pages
        previous_context = ""
        if context.get('previous_pages'):
            overlap_lines = []
            for p in context['previous_pages']:
                pg_num = p.get('page_number', '?')
                title = p.get('title', '')
                content_snippet = p.get('content', '')[:500].strip()
                if content_snippet:
                    overlap_lines.append(f"  [Page {pg_num} - {title}]: {content_snippet}...")
                else:
                    overlap_lines.append(f"  [Page {pg_num} - {title}]")
            previous_context = "\n**Overlap from previous tranche**:\n" + "\n".join(overlap_lines)

        # Build retry fix instructions if this is a retry
        retry_section = ""
        if context.get('is_retry') and context.get('retry_fix_instructions'):
            retry_section = context['retry_fix_instructions']

        # Build case study context if this page belongs to one
        case_study_section = ""
        if case_study_context:
            case_study_section = f"""
---

**CRITICAL - COMPLETE CASE STUDY CONTEXT**:

This page (Page {page_map['page_number']}) is part of a MULTI-PAGE CASE STUDY:
- **Case Study Title**: {case_study_context['title']}
- **Pages**: {case_study_context['start_page']}-{case_study_context['end_page']}

**FULL CASE STUDY CONTENT** (ALL pages):
{case_study_context['full_context']}

---

**IMPORTANT INSTRUCTIONS FOR MULTI-PAGE CONTEXT**:
1. You can see nearby pages above (pages {case_study_context['start_page']}-{case_study_context['end_page']})
2. When explaining Page {page_map['page_number']}, USE INFORMATION FROM ALL VISIBLE PAGES
3. If the current page shows calculations or questions, look for related information in nearby pages
4. Explain this page in context of surrounding pages, not as an isolated page
5. Reference other pages when relevant: "As shown on Page X..." or "Page Y provides..."
6. Understand the flow: how this page connects to previous and following pages

---
"""

        prompt = f"""Create objective study notes from lecture material.

{retry_section}

STRICT OUTPUT FORMAT - You MUST write as encyclopedic reference material:
- Write like a textbook or Wikipedia article
- NEVER use first person ("I", "me", "we")
- NEVER pretend to be teaching a class
- NEVER address readers directly ("you")
- Use ONLY factual, third-person descriptions

FORBIDDEN (will cause legal issues):
❌ "I am Hardy Hulley"
❌ "Welcome to my class"
❌ "Let me explain"
❌ "We will study"
❌ ANY phrase suggesting you are the professor

REQUIRED: Write like encyclopedia entries:
✅ "**Net Present Value (NPV)** is an investment evaluation method..."
✅ "This lecture covers the following topics..."
✅ "The course material explains..."

Course: {context['subject']}, Week {context['week_number']}

**FORMATTING REQUIREMENTS**:
- Use **Bold Text** (double asterisks) for key concepts, important terms, and emphasis
- Use *Italic* (single asterisk) for definitions and technical terms
- Structure content with clear sections
- Keep formatting professional and readable

**Example Good Formatting**:
**Free Cash Flow (FCF)** is the cash generated by a company's operations minus capital expenditures. This is a *core metric* for company valuation.

**Key Points**:
- **EBIT** uses after-tax values to reflect actual available cash
- *Capital expenditures* represent investments needed to maintain and expand business

{previous_context}
{case_study_section}

**CONTENT APPROACH** for Page {page_map['page_number']}: {page_map['title']}:
- Explain all concepts clearly and systematically
- Build understanding step-by-step with examples
- Cover EVERY concept - nothing can be skipped for exam prep
- Connect to previous knowledge when relevant
- Highlight exam-critical material

**LECTURE MATERIAL**:

{full_text if full_text else '(No text content)'}

{f"**Visual Elements**: {chr(10).join(image_info)}" if image_info else ''}

{f"**Mathematical Content**: {chr(10).join(formula_info)}" if formula_info else ''}

{f"**Structured Table Data**: {chr(10).join(table_info)}" if table_info else ''}

---

**CRITICAL - STRICT ADHERENCE TO PPT/PDF STRUCTURE**:
- You MUST strictly follow the original structure and sequence of the PPT/PDF
- If a page contains multiple figures/tables (e.g., Figure 2.5, Figure 2.6), you MUST explain EVERY figure on the page
- When explaining Figure 2.5, use ONLY numbers from Figure 2.5; when explaining Figure 2.6, use ONLY numbers from Figure 2.6
- DO NOT mix numbers from different figures, even if they are logically related
- You may state relationships between figures (e.g., "Figure 2.6 builds on Figure 2.5"), but keep each figure's data clearly separated
- Each figure/table explanation MUST include ALL specific numbers from that figure - do not omit or generalize
- NEVER skip explaining any figure/table that appears on the page

**ABSOLUTE PROHIBITION ON HYPOTHETICAL NUMBERS**:
- NEVER create teaching examples with hypothetical or assumed numbers
- NEVER write "假设" (assume), "示意" (illustrative), "演示目的" (for demonstration), or similar phrases
- NEVER write "For example, assume...", "Let's say...", or "Suppose..."
- ALL numbers MUST come directly from the PDF/PPT - no exceptions
- If you need to demonstrate a calculation, use ONLY the actual numbers from the figures/tables

---

**CREATE STUDY NOTES** for Page {page_map['page_number']}: {page_map['title']}

## Page Overview

[Write 2-3 sentences explaining what this page covers and how it fits into the overall course. Use third-person perspective: "This page introduces..." not "Let me introduce..."]

## Detailed Concept Explanation

[Explain EVERY concept on the page systematically. For each main idea:

1. **Define the concept clearly** using **bold** for key terms
2. Provide the *technical definition* in italics
3. Explain why it matters for the course
4. Give concrete examples or analogies
5. Show calculations or derivations step-by-step
6. Connect to related concepts covered previously
7. Highlight exam-relevant aspects

Write in third-person study notes style (e.g., "This concept demonstrates..." not "Let me explain..."). Use proper markdown formatting with **bold** and *italic* to emphasize key points. Build understanding systematically without conversational filler or impersonating any instructor.]

{f'''
## Visual Content Analysis

**CRITICAL FOR TABLES/FIGURES WITH DATA**: If the visual content contains tabular data (rows, columns, numbers):
- **USE ONLY EXACT NUMBERS FROM THE SLIDE** - The PPT/PDF is the single source of truth
- NEVER invent hypothetical numbers or create "example" calculations with different values
- NEVER write "For example, assume sales of $X..." or "Let's say revenue is $Y..."
- If the table shows 25%, use 25%; if it shows 30%, use 30% - use exactly what's there
- The PPT content is always correct (except obvious typos); explain it, don't modify it

**MANDATORY TABLE EXPLANATION REQUIREMENTS - ZERO TOLERANCE FOR SKIPPING**:
- You MUST explain EVERY SINGLE ROW in the table - no exceptions, no skipping
- You MUST explain EVERY SINGLE COLUMN and what it represents
- You MUST explain EVERY SINGLE CELL in the table - each individual number must be explained
- You MUST explain EVERY SINGLE NUMBER and its significance
- You MUST explain EVERY SINGLE CALCULATION step - show how each number is derived
- ALL numbers are logically connected - if you skip one number, the entire explanation breaks down
- For tables with multiple years/periods: explain EVERY year/period including Year 0, Year 1, Year 2, etc.
- For tables with multiple line items: explain EVERY line item without exception
- If a table has 10 rows and 5 columns (50 cells), you must explain all 50 numbers
- NEVER write "similar calculations apply" or "the pattern continues" - explain each number explicitly

[For each visual: Describe what it shows and explain its significance with proper emphasis using **bold** for key elements.]
''' if image_info else ''}

{f'''
## Mathematical Formulas and Calculations

[For each formula:
- Explain components with **bold** for key variables
- Show step-by-step derivations
- Provide calculation examples
- Explain practical applications]
''' if formula_info else ''}

## Key Takeaways

[Structured summary of main points:
- Use **bold** for critical concepts
- List exam-relevant material
- Note common mistakes to avoid
- Provide memory aids or patterns]

---

**IMPORTANT**: Write in clear, structured English as study material for {context['student_level']} level students. Be thorough with proper formatting and professional tone. Use third-person perspective throughout."""

        return prompt

    def _build_chunk_explanation_prompt(
        self,
        page_map: Dict,
        chunk_blocks: List[Dict],
        context: Dict,
        chunk_idx: int,
        total_chunks: int,
        case_study_context: Optional[Dict] = None
    ) -> str:
        """Build prompt for chunk (same as sync version)"""
        # Get text content
        text_blocks = [
            block.get('text', '') for block in chunk_blocks
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image/formula info
        image_info = [
            f"[Image with OCR text: {block.get('ocr_text', 'No text')[:50]}...]"
            for block in chunk_blocks if block['type'] == 'image'
        ]
        formula_info = [
            block.get('text', '') for block in chunk_blocks
            if block['type'] == 'formula'
        ]

        # Get table info
        table_info = []
        for block in chunk_blocks:
            if block['type'] == 'table':
                markdown = block.get('markdown', '')
                if markdown:
                    table_info.append(f"[Table with {block.get('rows', 0)} rows × {block.get('columns', 0)} columns:\n{markdown}\n]")

        # Build context
        previous_context = ""
        if context.get('previous_pages'):
            overlap_lines = []
            for p in context['previous_pages']:
                pg_num = p.get('page_number', '?')
                title = p.get('title', '')
                content_snippet = p.get('content', '')[:500].strip()
                if content_snippet:
                    overlap_lines.append(f"  [Page {pg_num} - {title}]: {content_snippet}...")
                else:
                    overlap_lines.append(f"  [Page {pg_num} - {title}]")
            previous_context = "\n**Overlap from previous tranche**:\n" + "\n".join(overlap_lines)

        # Build case study context if applicable
        case_study_section = ""
        if case_study_context:
            case_study_section = f"""
**NOTE**: Page {page_map['page_number']} is part of case study '{case_study_context['title']}' (pages {case_study_context['start_page']}-{case_study_context['end_page']}).
Use information from the complete case study when explaining this section."""

        chunk_context = ""
        if total_chunks > 1:
            chunk_context = f"""
**NOTE**: This is Part {chunk_idx + 1} of {total_chunks} for this page. Focus ONLY on the content blocks provided below.
Do NOT try to cover the entire page - other parts will be explained separately."""

        prompt = f"""Create objective study notes from lecture material.

STRICT OUTPUT FORMAT - You MUST write as encyclopedic reference material:
- Write like a textbook or Wikipedia article
- NEVER use first person ("I", "me", "we")
- NEVER pretend to be teaching a class
- NEVER address readers directly ("you")
- Use ONLY factual, third-person descriptions

FORBIDDEN (will cause legal issues):
❌ "I am Hardy Hulley"
❌ "Welcome to my class"
❌ "Let me explain"
❌ "We will study"
❌ ANY phrase suggesting you are the professor

REQUIRED: Write like encyclopedia entries:
✅ "**Net Present Value (NPV)** is an investment evaluation method..."
✅ "This lecture covers the following topics..."
✅ "The course material explains..."

Course: {context['subject']}, Week {context['week_number']}

**FORMATTING REQUIREMENTS**:
- Use **Bold Text** (double asterisks) for key concepts, important terms, and emphasis
- Use *Italic* (single asterisk) for definitions and technical terms
- Structure content with clear sections
- Keep formatting professional and readable

**Example Good Formatting**:
**Free Cash Flow (FCF)** is the cash generated by a company's operations minus capital expenditures. This is a *core metric* for company valuation.

**Key Points**:
- **EBIT** uses after-tax values to reflect actual available cash
- *Capital expenditures* represent investments needed to maintain and expand business

{previous_context}
{case_study_section}
{chunk_context}

**CONTENT APPROACH** for Page {page_map['page_number']}: {page_map['title']} (Part {chunk_idx + 1}/{total_chunks}):
- Explain all concepts clearly and systematically
- Build understanding step-by-step with examples
- Cover EVERY concept - nothing can be skipped for exam prep
- Connect to previous knowledge when relevant
- Highlight exam-critical material

**CONTENT TO EXPLAIN**:

{full_text if full_text else '(No text content in this part)'}

{f"**Visual Elements**: {chr(10).join(image_info)}" if image_info else ''}

{f"**Mathematical Content**: {chr(10).join(formula_info)}" if formula_info else ''}

{f"**Structured Table Data**: {chr(10).join(table_info)}" if table_info else ''}

---

**CREATE STUDY NOTES** for this section:

[Write detailed study notes that explain every concept. Use third-person perspective (e.g., "This concept demonstrates..." not "Let me explain..."). Apply proper markdown formatting with **bold** and *italic* to emphasize key points. Build understanding systematically without conversational filler or impersonating any instructor.]

{f"[For each visual: Describe what it shows and explain its significance with proper emphasis.]" if image_info else ""}

{f"[For each formula: Explain components with **bold**, provide examples, and show applications.]" if formula_info else ""}

{f"[For each table: Explain the data structure, analyze the numbers, and connect to the concepts being taught.]" if table_info else ""}

---

Write in clear, structured English as study material for {context['student_level']} level students. Be thorough with proper formatting and professional tone."""

        return prompt

    async def _generate_prerequisites_async(self, content_map: Dict, subject: str) -> str:
        """Generate prerequisites section (ASYNC)"""
        logger.debug("Generating prerequisites...")

        # Get overview
        first_page_titles = []
        for page in content_map['pages'][:3]:
            first_page_titles.append(f"Page {page['page_number']}: {page['title']}")
        first_titles_str = '\n'.join(first_page_titles)

        prompt = f"""You are creating comprehensive exam preparation material for {subject}.

Before students can understand this material, they need certain prerequisite knowledge.

Based on the following topic overview:
- Total pages: {content_map['document_info']['total_pages']}
- Has mathematical formulas: {content_map['document_info']['has_formulas']}
- Has diagrams/images: {content_map['document_info']['has_images']}

First 3 page titles:
{first_titles_str}

**Task**: Write a "Prerequisites & Foundation" section that:
1. Lists the prerequisite knowledge students need
2. Briefly explains each prerequisite concept
3. Explains why each is needed for this material

Assume students have ZERO prior knowledge. Explain everything from first principles.

**Prerequisites & Foundation**:"""

        return await self.llm.generate_text_async(
            prompt=prompt,
            temperature=0.5,
            max_tokens=3000  # Quality-driven: comprehensive prerequisites
        )

    async def _generate_comprehensive_summary_async(
        self,
        content_map: Dict,
        generated_pages: List[Dict],
        subject: str
    ) -> str:
        """Generate comprehensive summary (ASYNC)"""
        logger.debug("Generating comprehensive summary...")

        all_titles = [p['title'] for p in generated_pages]

        prompt = f"""You have generated comprehensive explanations for a complete {subject} lecture.

**All pages covered** ({len(generated_pages)} pages):
{chr(10).join(f"{i+1}. {title}" for i, title in enumerate(all_titles))}

**Task**: Write a comprehensive summary that:

1. **Overview**: Brief overview of what was covered (2-3 sentences)

2. **Key Concepts Review**: List and briefly explain every major concept covered, organized by topic

3. **Critical Formulas**: List all important formulas with brief description

4. **Important Relationships**: Explain how concepts connect to each other

5. **Exam Preparation**: What students absolutely must know for the exam

This summary should help students review the entire document efficiently while ensuring they don't miss anything critical.

**Comprehensive Summary**:"""

        return await self.llm.generate_text_async(
            prompt=prompt,
            temperature=0.4,
            max_tokens=5000  # Quality-driven: comprehensive summary
        )

    def _generate_exam_checklist(
        self,
        content_map: Dict,
        generated_pages: List[Dict]
    ) -> List[Dict]:
        """Generate exam checklist (SYNC - same as before)"""
        logger.debug("Generating exam checklist...")

        checklist = []

        for page in generated_pages:
            page_num = page['page_number']

            checklist.append({
                'category': 'page_completion',
                'page': page_num,
                'item': f"Review and understand all content on Page {page_num}: {page['title']}",
                'completed': False
            })

            for formula in page.get('formulas', []):
                formula_text = formula.get('text', '')
                if formula_text:
                    checklist.append({
                        'category': 'formula_mastery',
                        'page': page_num,
                        'item': f"Memorize and understand: {formula_text[:50]}...",
                        'completed': False
                    })

            for term in page.get('technical_terms', [])[:5]:
                checklist.append({
                    'category': 'term_definition',
                    'page': page_num,
                    'item': f"Define and explain: {term}",
                    'completed': False
                })

            for i, img in enumerate(page.get('images', []), 1):
                checklist.append({
                    'category': 'visual_understanding',
                    'page': page_num,
                    'item': f"Understand visual element {i}: {img.get('type', 'image')}",
                    'completed': False
                })

        return checklist


if __name__ == "__main__":
    print("AsyncComprehensiveGenerator module loaded successfully")
    print("This module enables parallel processing for faster generation")
