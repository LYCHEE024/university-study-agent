"""
Comprehensive Generator Service - Generate comprehensive, exam-focused learning documents

This service generates page-by-page comprehensive explanations that:
- Explain EVERY word, concept, and term
- Assume ZERO prior knowledge
- Describe ALL images in detail
- Derive ALL formulas step-by-step
- Focus on exam preparation
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging
from app.services.content_classifier import ContentClassifier
from app.services.content_chunker import ContentChunker
from app.config.subject_config import SubjectConfig

logger = logging.getLogger(__name__)


class ComprehensiveGenerator:
    """Generate comprehensive, exam-focused learning documents"""

    def __init__(self, llm_service, image_descriptor, rag_service=None, subject_config: Optional[SubjectConfig] = None):
        """
        Initialize generator

        Args:
            llm_service: LLM service for text generation (e.g., DeepSeekService)
            image_descriptor: ImageDescriptor service for image descriptions
            rag_service: Optional RAG service for context retrieval
            subject_config: Optional subject-specific configuration
        """
        self.llm = llm_service
        self.image_descriptor = image_descriptor
        self.rag_service = rag_service
        self.subject_config = subject_config
        self.content_classifier = ContentClassifier()  # Add content classifier
        self.content_chunker = ContentChunker(max_tokens=90000)  # 90k tokens (10% buffer below 96k limit)
        logger.info("ComprehensiveGenerator initialized with ContentClassifier and ContentChunker")

    def generate_comprehensive_document(
        self,
        content_map: Dict,
        processed_data: Dict,
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict:
        """
        Generate comprehensive learning document with 100% coverage

        Args:
            content_map: Content map from ContentMapper
            processed_data: Processed data from PDFProcessor/PPTProcessor
            subject: Subject name
            week_number: Week number
            student_level: Student level (beginner/intermediate/advanced)
            language: Language code (en/zh)

        Returns:
            {
                'metadata': {...},
                'prerequisites': '...',
                'pages': [
                    {
                        'page_number': 1,
                        'title': '...',
                        'content': '...',
                        'images': [...],
                        'formulas': [...],
                        'technical_terms': [...]
                    }
                ],
                'summary': '...',
                'exam_checklist': [...]
            }
        """
        logger.info(f"Generating comprehensive document for {subject} Week {week_number}")
        logger.info(f"Total pages to process: {content_map['document_info']['total_pages']}")

        document = {
            'metadata': {
                'subject': subject,
                'week_number': week_number,
                'student_level': student_level,
                'language': language,
                'generated_at': datetime.now().isoformat(),
                'generation_type': 'comprehensive'
            },
            'prerequisites': self._generate_prerequisites(content_map, subject),
            'pages': [],
            'summary': None,
            'exam_checklist': []
        }

        # Generate explanation for each page
        for i, page_map in enumerate(content_map['pages']):
            logger.info(
                f"Processing page {page_map['page_number']}/{len(content_map['pages'])}"
            )

            page_explanation = self._generate_page_explanation(
                page_map=page_map,
                processed_data=processed_data,
                context={
                    'subject': subject,
                    'week_number': week_number,
                    'student_level': student_level,
                    'language': language,
                    'previous_pages': document['pages'][-3:] if document['pages'] else []
                }
            )

            # Only add page if it has academic content (skip metadata-only pages)
            if page_explanation is not None:
                document['pages'].append(page_explanation)

        # Generate comprehensive summary
        logger.info("Generating comprehensive summary...")
        document['summary'] = self._generate_comprehensive_summary(
            content_map, document['pages'], subject
        )

        # Generate exam checklist
        logger.info("Generating exam preparation checklist...")
        document['exam_checklist'] = self._generate_exam_checklist(
            content_map, document['pages']
        )

        logger.info("Comprehensive document generation complete")

        return document

    def _generate_prerequisites(self, content_map: Dict, subject: str) -> str:
        """Generate prerequisites section"""
        logger.debug("Generating prerequisites...")

        # Get overview of content
        first_page_titles = self._get_first_page_titles(content_map, 3)

        prompt = f"""You are creating comprehensive exam preparation material for {subject}.

Before students can understand this material, they need certain prerequisite knowledge.

Based on the following topic overview:
- Total pages: {content_map['document_info']['total_pages']}
- Has mathematical formulas: {content_map['document_info']['has_formulas']}
- Has diagrams/images: {content_map['document_info']['has_images']}

First 3 page titles:
{first_page_titles}

**Task**: Write a "Prerequisites & Foundation" section that:
1. Lists the prerequisite knowledge students need
2. Briefly explains each prerequisite concept
3. Explains why each is needed for this material

Assume students have ZERO prior knowledge. Explain everything from first principles.

**Prerequisites & Foundation**:"""

        return self.llm.generate_text_sync(
            prompt=prompt,
            temperature=0.5,
            max_tokens=800
        )

    def _generate_page_explanation(
        self,
        page_map: Dict,
        processed_data: Dict,
        context: Dict
    ) -> Dict:
        """Generate comprehensive explanation for a single page"""
        page_num = page_map['page_number']

        logger.debug(f"Generating explanation for page {page_num}")

        # Find the processed page data
        processed_page = next(
            (p for p in processed_data['pages'] if p['page_number'] == page_num),
            None
        )

        if not processed_page:
            logger.error(f"Could not find processed data for page {page_num}")
            return {
                'page_number': page_num,
                'title': page_map['title'],
                'content': f"[Error: Could not process page {page_num}]",
                'images': [],
                'formulas': [],
                'technical_terms': [],
                'word_count': 0
            }

        # Classify content blocks to filter out metadata
        logger.debug(f"Classifying content blocks for page {page_num}")
        classified_blocks = self.content_classifier.classify_content_blocks(
            processed_page['content_blocks'],
            page_number=page_num
        )

        # Filter to academic blocks only (skip metadata)
        academic_blocks = self.content_classifier.get_academic_blocks_only(classified_blocks)

        # Log classification summary
        classification_summary = self.content_classifier.get_classification_summary(classified_blocks)
        logger.info(
            f"Page {page_num} classification: {classification_summary['academic_blocks']} academic, "
            f"{classification_summary['metadata_blocks']} metadata blocks filtered out"
        )

        # SKIP pages with zero academic content (metadata-only pages)
        if not academic_blocks:
            logger.info(f"Page {page_num}: SKIPPED - No academic content after filtering")
            return None  # Return None to indicate this page should be skipped

        # Check if we need to chunk the academic blocks (to stay under 96k token limit)
        base_prompt_tokens = 1500  # Estimated tokens for base prompt structure
        needs_chunking = self.content_chunker.should_chunk(academic_blocks, base_prompt_tokens)

        if needs_chunking:
            # Chunk the content and generate explanation in chunks
            logger.info(f"Page {page_num}: Content requires chunking to stay under token limit")
            explanation_text = self._generate_chunked_explanation(
                page_map, academic_blocks, context, base_prompt_tokens
            )
        else:
            # Generate explanation normally (no chunking needed)
            logger.debug(f"Page {page_num}: Content fits in single request")

            # Create filtered processed_page with only academic content
            processed_page_filtered = processed_page.copy()
            processed_page_filtered['content_blocks'] = academic_blocks

            # Build comprehensive prompt (using filtered academic content only)
            prompt = self._build_page_explanation_prompt(
                page_map, processed_page_filtered, context
            )

            # Generate explanation
            logger.debug(f"Generating LLM explanation for page {page_num}")
            explanation_text = self.llm.generate_text_sync(
                prompt=prompt,
                temperature=0.4,
                max_tokens=8000  # Use higher limit with new endpoint
            )

        # Process images on this page (from academic blocks only)
        image_descriptions = []
        for block in academic_blocks:
            if block['type'] == 'image':
                logger.debug(f"Generating image description for page {page_num}")
                desc = self.image_descriptor.describe_image(
                    image_data=block.get('image_data'),
                    ocr_text=block.get('ocr_text', ''),
                    context_before=block.get('context_before', ''),
                    context_after=block.get('context_after', ''),
                    page_number=page_num
                )
                image_descriptions.append(desc)

        # Extract formulas (from academic blocks only)
        formulas = [
            block for block in academic_blocks
            if block['type'] == 'formula'
        ]

        # Extract technical terms
        all_terms = set()
        for block in page_map['blocks']:
            all_terms.update(block.get('technical_terms', []))

        return {
            'page_number': page_num,
            'title': page_map['title'],
            'content': explanation_text,
            'images': image_descriptions,
            'formulas': formulas,
            'technical_terms': list(all_terms),
            'word_count': len(explanation_text.split())
        }

    def _build_page_explanation_prompt(
        self,
        page_map: Dict,
        processed_page: Dict,
        context: Dict
    ) -> str:
        """Build detailed prompt for page explanation"""
        # Get all text content from page
        text_blocks = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image info
        image_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'image':
                ocr = block.get('ocr_text', 'No text')
                image_info.append(f"[Image with OCR text: {ocr[:50]}...]")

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
            prev_titles = [p['title'] for p in context['previous_pages']]
            previous_context = f"\n**Previous pages covered**: {', '.join(prev_titles)}"

        prompt = f"""You are creating comprehensive exam preparation material for {context['subject']}, Week {context['week_number']}.

{previous_context}

**CRITICAL REQUIREMENTS**:
1. Explain EVERY concept, term, and sentence on this page
2. Assume student has ZERO prior knowledge - define everything
3. Cannot omit ANY content - students need this for their exam
4. Define ALL technical terms when first mentioned
5. Explain ALL visual content in detail
6. Derive ALL formulas step-by-step

=== PAGE {page_map['page_number']}: {page_map['title']} ===

**FULL PAGE CONTENT**:
{full_text if full_text else '(No text content)'}

**IMAGES ON THIS PAGE**:
{chr(10).join(image_info) if image_info else 'No images'}

**FORMULAS ON THIS PAGE**:
{chr(10).join(formula_info) if formula_info else 'No formulas'}

**STRUCTURED TABLE DATA**:
{chr(10).join(table_info) if table_info else 'No tables'}

**TASK**: Write a comprehensive explanation following this structure:

## Page {page_map['page_number']}: {page_map['title']}

### Context
[2-3 sentences: Where does this page fit in the overall topic? Why is it important for the exam?]

### Complete Explanation

[For EACH paragraph/concept on the page:]

**Concept: [Name]**
- **What it is**: [Clear definition in simple terms]
- **Detailed explanation**: [Break down the concept step-by-step, explain every part]
- **Why it matters**: [Relevance for understanding or exam]
- **Example**: [If applicable, provide a simple example]
- **Connection**: [How it relates to previous concepts]

[Repeat for every concept on the page - DO NOT skip anything]

### Technical Terms Defined

[For every technical term mentioned:]
- **[Term]**: [Complete definition with explanation]

### Visual Elements Explained

**CRITICAL FOR TABLES/FIGURES WITH DATA**:
- **USE ONLY EXACT NUMBERS FROM THE SLIDE** - The PPT/PDF is the single source of truth
- NEVER invent hypothetical numbers or create "example" calculations with different values
- NEVER write "For example, assume sales of $X..." or "Let's say revenue is $Y..."
- If the table shows 25%, use 25%; if it shows 30%, use 30% - use exactly what's there
- The PPT content is always correct (except obvious typos); explain it, don't modify it

[For each image/diagram:]
- **Description**: [What the visual shows]
- **Key elements**: [List and explain each component - use exact numbers from the visual]
- **Relationships**: [How elements connect]
- **Purpose**: [What concept it teaches]

### Formulas Derived

[For each formula:]
- **Formula**: [Write the formula]
- **Variables**: [Define each variable]
- **Derivation**: [Step-by-step how the formula works]
- **Example calculation**: [Show how to use it]

### Exam Focus

**What students must memorize**:
- [Key points to remember]

**What will be tested**:
- [Likely exam question types]

**Common mistakes to avoid**:
- [Pitfalls students encounter]

---

Write in clear, accessible {context['language']} suitable for {context['student_level']} level. Be exhaustively thorough - students depend on this for exam success."""

        return prompt

    def _generate_comprehensive_summary(
        self,
        content_map: Dict,
        generated_pages: List[Dict],
        subject: str
    ) -> str:
        """Generate comprehensive summary ensuring nothing is missed"""
        logger.debug("Generating comprehensive summary...")

        # Extract key points from all pages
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

        return self.llm.generate_text_sync(
            prompt=prompt,
            temperature=0.4,
            max_tokens=1500
        )

    def _generate_exam_checklist(
        self,
        content_map: Dict,
        generated_pages: List[Dict]
    ) -> List[Dict]:
        """Generate exam preparation checklist"""
        logger.debug("Generating exam checklist...")

        checklist = []

        # Collect all concepts
        for page in generated_pages:
            page_num = page['page_number']

            # Add general page completion
            checklist.append({
                'category': 'page_completion',
                'page': page_num,
                'item': f"Review and understand all content on Page {page_num}: {page['title']}",
                'completed': False
            })

            # Add formula mastery
            for formula in page.get('formulas', []):
                formula_text = formula.get('text', '')
                if formula_text:
                    checklist.append({
                        'category': 'formula_mastery',
                        'page': page_num,
                        'item': f"Memorize and understand: {formula_text[:50]}...",
                        'completed': False
                    })

            # Add term definitions
            for term in page.get('technical_terms', [])[:5]:  # Top 5 per page
                checklist.append({
                    'category': 'term_definition',
                    'page': page_num,
                    'item': f"Define and explain: {term}",
                    'completed': False
                })

            # Add image understanding
            for i, img in enumerate(page.get('images', []), 1):
                checklist.append({
                    'category': 'visual_understanding',
                    'page': page_num,
                    'item': f"Understand visual element {i}: {img.get('type', 'image')}",
                    'completed': False
                })

        return checklist

    def _get_first_page_titles(self, content_map: Dict, count: int) -> str:
        """Get titles of first N pages"""
        titles = []
        for page in content_map['pages'][:count]:
            titles.append(f"Page {page['page_number']}: {page['title']}")
        return '\n'.join(titles)

    def _generate_chunked_explanation(
        self,
        page_map: Dict,
        academic_blocks: List[Dict],
        context: Dict,
        base_prompt_tokens: int
    ) -> str:
        """
        Generate explanation for page by chunking content blocks

        Args:
            page_map: Page map from ContentMapper
            academic_blocks: Academic content blocks (metadata already filtered)
            context: Generation context (subject, week, language, etc.)
            base_prompt_tokens: Estimated tokens in base prompt

        Returns:
            Combined explanation text from all chunks
        """
        page_num = page_map['page_number']

        # Chunk the blocks
        chunks = self.content_chunker.chunk_blocks(
            academic_blocks,
            page_number=page_num,
            base_prompt_tokens=base_prompt_tokens
        )

        logger.info(
            f"Page {page_num}: Processing {len(chunks)} chunk(s) to stay under token limit"
        )

        # Generate explanation for each chunk
        chunk_explanations = []
        for chunk in chunks:
            chunk_idx = chunk['chunk_index']
            total_chunks = chunk['total_chunks']
            chunk_blocks = chunk['blocks']

            logger.info(
                f"Page {page_num}: Generating explanation for chunk {chunk_idx + 1}/{total_chunks} "
                f"({len(chunk_blocks)} blocks, ~{chunk['estimated_tokens']} tokens)"
            )

            # Build prompt for this chunk
            chunk_prompt = self._build_chunk_explanation_prompt(
                page_map, chunk_blocks, context, chunk_idx, total_chunks
            )

            # Generate explanation for this chunk
            chunk_explanation = self.llm.generate_text_sync(
                prompt=chunk_prompt,
                temperature=0.4,
                max_tokens=8000  # Use higher limit with new endpoint
            )

            chunk_explanations.append(chunk_explanation)

        # Combine all chunk explanations
        if len(chunk_explanations) == 1:
            # Only one chunk, return as-is
            combined_explanation = chunk_explanations[0]
        else:
            # Multiple chunks, combine with section markers
            combined_explanation = "\n\n".join([
                f"### Part {i+1}/{len(chunk_explanations)}\n\n{exp}"
                for i, exp in enumerate(chunk_explanations)
            ])

        logger.info(
            f"Page {page_num}: Combined {len(chunk_explanations)} chunk explanations "
            f"({len(combined_explanation.split())} words total)"
        )

        return combined_explanation

    def _build_chunk_explanation_prompt(
        self,
        page_map: Dict,
        chunk_blocks: List[Dict],
        context: Dict,
        chunk_idx: int,
        total_chunks: int
    ) -> str:
        """
        Build prompt for explaining a chunk of content blocks

        Args:
            page_map: Page map from ContentMapper
            chunk_blocks: Blocks in this chunk
            context: Generation context
            chunk_idx: Chunk index (0-based)
            total_chunks: Total number of chunks

        Returns:
            Prompt string for LLM
        """
        # Get text content from chunk blocks
        text_blocks = [
            block.get('text', '') for block in chunk_blocks
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image info
        image_info = []
        for block in chunk_blocks:
            if block['type'] == 'image':
                ocr = block.get('ocr_text', 'No text')
                image_info.append(f"[Image with OCR text: {ocr[:50]}...]")

        # Get formula info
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

        # Build context from previous pages
        previous_context = ""
        if context.get('previous_pages'):
            prev_titles = [p['title'] for p in context['previous_pages']]
            previous_context = f"\n**Previous pages covered**: {', '.join(prev_titles)}"

        # Chunk-specific messaging
        if total_chunks > 1:
            chunk_context = f"""
**NOTE**: This is Part {chunk_idx + 1} of {total_chunks} for this page. Focus ONLY on the content blocks provided below.
Do NOT try to cover the entire page - other parts will be explained separately."""
        else:
            chunk_context = ""

        prompt = f"""You are creating comprehensive exam preparation material for {context['subject']}, Week {context['week_number']}.

{previous_context}
{chunk_context}

**CRITICAL REQUIREMENTS**:
1. Explain EVERY concept, term, and sentence in the content blocks below
2. Assume student has ZERO prior knowledge - define everything
3. Cannot omit ANY content - students need this for their exam
4. Define ALL technical terms when first mentioned
5. Explain ALL visual content in detail
6. Derive ALL formulas step-by-step

=== PAGE {page_map['page_number']}: {page_map['title']} (Part {chunk_idx + 1}/{total_chunks}) ===

**CONTENT FOR THIS PART**:
{full_text if full_text else '(No text content in this part)'}

**IMAGES IN THIS PART**:
{chr(10).join(image_info) if image_info else 'No images in this part'}

**FORMULAS IN THIS PART**:
{chr(10).join(formula_info) if formula_info else 'No formulas in this part'}

**STRUCTURED TABLE DATA IN THIS PART**:
{chr(10).join(table_info) if table_info else 'No tables in this part'}

**TASK**: Write a comprehensive explanation following this structure:

### Complete Explanation

[For EACH paragraph/concept in this part:

]

**Concept: [Name]**
- **What it is**: [Clear definition in simple terms]
- **Detailed explanation**: [Break down step-by-step, explain every part]
- **Why it matters**: [Relevance for understanding or exam]
- **Example**: [If applicable, provide a simple example]
- **Connection**: [How it relates to previous concepts]

[Repeat for every concept - DO NOT skip anything]

### Technical Terms Defined

[For every technical term mentioned in this part:]
- **[Term]**: [Complete definition with explanation]

### Visual Elements Explained

[For each image/diagram in this part:]
- **Description**: [What the visual shows]
- **Key elements**: [List and explain each component]

### Formulas Derived

[For each formula in this part:]
- **Formula**: [Write the formula]
- **Variables**: [Define each variable]
- **Derivation**: [Step-by-step how it works]

---

Write in clear, accessible {context['language']} suitable for {context['student_level']} level.
Be exhaustively thorough - students depend on this for exam success.
DO NOT add exam focus sections in partial explanations - focus only on explaining the content."""

        return prompt


if __name__ == "__main__":
    # Test the comprehensive generator
    print("ComprehensiveGenerator module loaded successfully")
    print("This module generates comprehensive, exam-focused learning documents")
