"""
Image Descriptor Service - Generate detailed descriptions of images for student learning

This service uses LLM to create comprehensive descriptions of images that students
cannot see, ensuring complete understanding of visual content for exam preparation.
"""

from typing import Dict, Optional, List
import base64
from io import BytesIO
from PIL import Image
import logging
import re

logger = logging.getLogger(__name__)


class ImageDescriptor:
    """Generate detailed descriptions of images for student learning"""

    def __init__(self, llm_service):
        """
        Initialize image descriptor

        Args:
            llm_service: LLM service (e.g., DeepSeekService) for generating descriptions
        """
        self.llm = llm_service
        logger.info("ImageDescriptor initialized")

    def describe_image(
        self,
        image_data: bytes,
        ocr_text: str,
        context_before: str,
        context_after: str,
        page_number: int
    ) -> Dict:
        """
        Generate comprehensive image description

        Args:
            image_data: Raw image bytes
            ocr_text: Text extracted from image via OCR
            context_before: Text appearing before the image
            context_after: Text appearing after the image
            page_number: Page/slide number where image appears

        Returns:
            Dictionary containing:
            {
                'description': 'Detailed description of the image',
                'type': 'diagram|chart|graph|photo|screenshot|table',
                'key_elements': ['element1', 'element2', ...],
                'educational_purpose': 'Why this visual is important',
                'connections': 'How it relates to text content',
                'exam_relevance': 'What students need to know for exam'
            }
        """
        logger.info(f"Generating description for image on page {page_number}")

        # Check if we actually have image data
        has_image_data = image_data is not None and len(image_data) > 0
        has_ocr_text = ocr_text and len(ocr_text.strip()) > 0

        if not has_image_data:
            logger.warning(f"No image data provided for page {page_number}")
            return self._create_empty_description(page_number, ocr_text, context_before)

        # Skip LLM call — LLM cannot see the actual image (no vision), only infers from text context
        # This prevents hallucinated "I will infer..." descriptions
        return self._create_empty_description(page_number, ocr_text, context_before)

        logger.info(f"Image size: {len(image_data)} bytes, OCR length: {len(ocr_text) if ocr_text else 0}")

        try:
            # Build prompt for LLM
            prompt = self._build_description_prompt(
                ocr_text, context_before, context_after, page_number, has_image_data, has_ocr_text
            )

            # Generate description using LLM
            description = self.llm.generate_text_sync(
                prompt=prompt,
                temperature=0.3,  # Lower temperature for factual descriptions
                max_tokens=800  # Increased from 600 to allow more detailed descriptions
            )

            # Parse and structure the response
            parsed_description = self._parse_description(description)

            logger.info(f"Image description generated: {parsed_description['type']}")

            return parsed_description

        except Exception as e:
            logger.error(f"Error generating image description: {str(e)}")
            # Return basic description as fallback
            return self._create_empty_description(page_number, ocr_text, context_before)

    def _create_empty_description(self, page_number: int, ocr_text: str, context_before: str) -> Dict:
        """Create a fallback empty description"""
        # When OCR text is long (table/figure with data), don't dump raw OCR into display description
        # The full OCR text is passed to the LLM via image_info separately for generation
        if ocr_text and len(ocr_text.strip()) > 80:
            display = f"Figure/table on page {page_number} (see generated explanation above)"
        else:
            display = f"Visual element on page {page_number}. {ocr_text[:100] if ocr_text else 'No text extracted.'}"
        return {
            'description': display,
            'type': 'image',
            'key_elements': [],
            'educational_purpose': 'Visual content',
            'connections': context_before[:50] if context_before else '',
            'exam_relevance': 'Review visual content'
        }

    def _build_description_prompt(
        self,
        ocr_text: str,
        context_before: str,
        context_after: str,
        page_number: int,
        has_image_data: bool = False,
        has_ocr_text: bool = False
    ) -> str:
        """
        Build detailed prompt for image description

        Args:
            ocr_text: Text from image OCR
            context_before: Text before image
            context_after: Text after image
            page_number: Page number
            has_image_data: Whether image data exists
            has_ocr_text: Whether OCR extracted text

        Returns:
            Formatted prompt string
        """

        # Truncate context if too long
        context_before_truncated = context_before[-400:] if len(context_before) > 400 else context_before
        context_after_truncated = context_after[:400] if len(context_after) > 400 else context_after

        # Enhanced instructions for images without OCR text (likely diagrams/charts)
        no_ocr_hint = ""
        if has_image_data and not has_ocr_text:
            no_ocr_hint = """
**IMPORTANT NOTE**: This image contains NO extractable text (no OCR), which typically indicates it is a:
- **Diagram** showing relationships, processes, or structures
- **Chart/Graph** displaying numerical data, trends, or comparisons
- **Illustration** depicting a concept visually
- **Photo/Screenshot** of a system, interface, or real-world example

Based on the surrounding context and subject matter, you must INFER what type of visual this likely is and provide a detailed, educational description as if you were looking at it. Use the context clues to determine what would logically be shown here.
"""

        prompt = f"""You are an expert educator helping a student understand lecture material for an exam. The student cannot see images, so you must describe them thoroughly and accurately.

**Context** (Page {page_number}):

**Text before image**:
{context_before_truncated if context_before_truncated else "(No text before)"}

**Text after image**:
{context_after_truncated if context_after_truncated else "(No text after)"}

**OCR text extracted from image**:
{ocr_text if ocr_text else "(No text in image - likely a diagram, chart, graph, or illustration)"}
{no_ocr_hint}

---

**Your task**: Provide a comprehensive, pedagogical description of this image that a student who cannot see it can understand completely. Think like a teacher explaining a visual aid during lecture.

Include the following in your description:

1. **Visual Type**: Identify what kind of visual this is (diagram, flowchart, bar chart, line graph, pie chart, table, process diagram, photo, screenshot, illustration, etc.). If no OCR text, infer from context.

2. **Main Content**: Describe what is shown in the image. Be specific and detailed about all visible elements. For diagrams/charts without text, infer the likely structure based on the subject and context.

3. **Key Elements**: List and explain each important component:
   - Labels, text, and annotations
   - Data points, values, or measurements
   - Arrows, connectors, or flow indicators
   - Colors, shapes, and their meanings
   - Axes, scales (if graph/chart)
   - Sections, regions, or groupings
   - Relationships between components

4. **Relationships & Flow**: What connections or relationships are illustrated? How do elements relate to each other? Is there a sequence or hierarchy?

5. **Educational Purpose**: Why is this visual included in the lecture? What concept does it teach or illustrate? What does it clarify that text alone cannot?

6. **Connection to Text**: How does this image relate to the surrounding text content? What does it add to the explanation? What would be confusing without this visual?

7. **Exam Relevance**: What specific details from this image must a student memorize for the exam? What patterns, relationships, or data points might be tested?

**Format your response clearly with these sections**. Write as if you are a teacher explaining this visual to a student during office hours - be thorough, clear, and pedagogical.

**Image Description**:"""

        return prompt

    def _parse_description(self, raw_description: str) -> Dict:
        """
        Parse LLM response into structured format

        Args:
            raw_description: Raw text response from LLM

        Returns:
            Structured dictionary with parsed components
        """

        description_dict = {
            'description': raw_description,
            'type': self._extract_visual_type(raw_description),
            'key_elements': self._extract_key_elements(raw_description),
            'educational_purpose': self._extract_purpose(raw_description),
            'connections': self._extract_connections(raw_description),
            'exam_relevance': self._extract_exam_relevance(raw_description)
        }

        return description_dict

    def _extract_visual_type(self, text: str) -> str:
        """
        Extract visual type from description

        Args:
            text: Description text

        Returns:
            Visual type string
        """
        text_lower = text.lower()

        # Define visual types in order of specificity
        types = [
            'flowchart', 'bar chart', 'line graph', 'pie chart',
            'scatter plot', 'histogram', 'diagram', 'chart', 'graph',
            'table', 'screenshot', 'photo', 'illustration', 'figure'
        ]

        for vtype in types:
            if vtype in text_lower:
                return vtype

        return 'image'

    def _extract_key_elements(self, text: str) -> List[str]:
        """
        Extract list of key elements mentioned

        Args:
            text: Description text

        Returns:
            List of key elements (max 10)
        """
        elements = []

        # Split into lines
        lines = text.split('\n')

        for line in lines:
            line_stripped = line.strip()

            # Look for numbered lists (1. 2. 3. etc)
            if re.match(r'^\d+[\.\)]\s+', line_stripped):
                element = re.sub(r'^\d+[\.\)]\s+', '', line_stripped)
                if element and len(element) > 5:
                    elements.append(element[:100])  # Truncate long elements

            # Look for bullet points
            elif line_stripped.startswith(('-', '•', '*', '○')):
                element = line_stripped.lstrip('-•*○').strip()
                if element and len(element) > 5:
                    elements.append(element[:100])

            # Look for "Key elements:" section
            elif 'key element' in line_stripped.lower() and ':' in line_stripped:
                # Next lines might contain elements
                continue

        # Remove duplicates while preserving order
        seen = set()
        unique_elements = []
        for elem in elements:
            elem_lower = elem.lower()
            if elem_lower not in seen:
                seen.add(elem_lower)
                unique_elements.append(elem)

        return unique_elements[:10]  # Top 10 elements

    def _extract_purpose(self, text: str) -> str:
        """
        Extract educational purpose from description

        Args:
            text: Description text

        Returns:
            Educational purpose string
        """
        purpose_section = ""

        # Look for purpose/teaching keywords
        purpose_keywords = [
            'purpose', 'teach', 'illustrate', 'demonstrate', 'show',
            'explain', 'help understand', 'visualize'
        ]

        sentences = text.split('.')

        for sentence in sentences:
            sentence_lower = sentence.lower()

            # Check if sentence contains purpose keywords
            if any(keyword in sentence_lower for keyword in purpose_keywords):
                purpose_section = sentence.strip()

                # If we found "educational purpose" section, use it
                if 'educational purpose' in sentence_lower or 'purpose' in sentence_lower:
                    # Might be a section header, get next sentence too
                    idx = sentences.index(sentence)
                    if idx + 1 < len(sentences):
                        purpose_section = sentence.strip() + '. ' + sentences[idx + 1].strip()
                    break

        # If no specific purpose found, extract a general statement
        if not purpose_section:
            # Look for sentences explaining what the image shows
            for sentence in sentences:
                if 'shows' in sentence.lower() or 'depicts' in sentence.lower():
                    purpose_section = sentence.strip()
                    break

        return purpose_section[:300] if purpose_section else "Provides visual representation of the concept"

    def _extract_connections(self, text: str) -> str:
        """
        Extract connections to text content

        Args:
            text: Description text

        Returns:
            Connection description string
        """
        connection_section = ""

        # Keywords indicating connections
        connection_keywords = [
            'connect', 'relation', 'relate', 'correspond', 'refer',
            'complement', 'support', 'illustrate'
        ]

        sentences = text.split('.')

        for sentence in sentences:
            sentence_lower = sentence.lower()

            # Check for connection keywords
            if any(keyword in sentence_lower for keyword in connection_keywords):
                connection_section = sentence.strip()

                # If we found "connection" section, prefer it
                if 'connection' in sentence_lower or 'relate' in sentence_lower:
                    # Get next sentence too for more context
                    idx = sentences.index(sentence)
                    if idx + 1 < len(sentences):
                        connection_section = sentence.strip() + '. ' + sentences[idx + 1].strip()
                    break

        return connection_section[:300] if connection_section else "Supports the surrounding text explanation"

    def _extract_exam_relevance(self, text: str) -> str:
        """
        Extract exam relevance information

        Args:
            text: Description text

        Returns:
            Exam relevance string
        """
        exam_section = ""

        # Keywords indicating exam relevance
        exam_keywords = [
            'exam', 'test', 'must know', 'memorize', 'important',
            'key point', 'critical', 'essential'
        ]

        sentences = text.split('.')

        for sentence in sentences:
            sentence_lower = sentence.lower()

            # Check for exam keywords
            if any(keyword in sentence_lower for keyword in exam_keywords):
                exam_section = sentence.strip()

                # If we found "exam relevance" section, prefer it
                if 'exam' in sentence_lower:
                    # Get additional context
                    idx = sentences.index(sentence)
                    if idx + 1 < len(sentences):
                        exam_section = sentence.strip() + '. ' + sentences[idx + 1].strip()
                    break

        return exam_section[:300] if exam_section else "Review this visual content for potential exam questions"

    def describe_multiple_images(
        self,
        images_data: List[Dict],
        page_number: int
    ) -> List[Dict]:
        """
        Generate descriptions for multiple images on the same page

        Args:
            images_data: List of image dictionaries with keys:
                - image_data: bytes
                - ocr_text: str
                - context_before: str
                - context_after: str
            page_number: Page number

        Returns:
            List of description dictionaries
        """
        descriptions = []

        for i, img_data in enumerate(images_data):
            logger.info(f"Describing image {i+1}/{len(images_data)} on page {page_number}")

            description = self.describe_image(
                image_data=img_data.get('image_data'),
                ocr_text=img_data.get('ocr_text', ''),
                context_before=img_data.get('context_before', ''),
                context_after=img_data.get('context_after', ''),
                page_number=page_number
            )

            descriptions.append(description)

        return descriptions

    def summarize_visual_content(
        self,
        image_descriptions: List[Dict],
        page_title: str
    ) -> str:
        """
        Create a summary of all visual content on a page

        Args:
            image_descriptions: List of image description dictionaries
            page_title: Title of the page

        Returns:
            Summary text
        """
        if not image_descriptions:
            return ""

        summary_parts = [f"Visual Content Summary for: {page_title}\n"]

        for i, desc in enumerate(image_descriptions, 1):
            summary_parts.append(f"\n**Visual {i}** ({desc['type']}):")
            summary_parts.append(f"- {desc['educational_purpose']}")

            if desc['key_elements']:
                summary_parts.append(f"- Key elements: {', '.join(desc['key_elements'][:3])}")

        return '\n'.join(summary_parts)


# Utility functions
def convert_image_to_base64(image_bytes: bytes) -> str:
    """
    Convert image bytes to base64 string

    Args:
        image_bytes: Raw image bytes

    Returns:
        Base64 encoded string
    """
    return base64.b64encode(image_bytes).decode('utf-8')


def resize_image_for_processing(image_bytes: bytes, max_size: int = 1024) -> bytes:
    """
    Resize image if too large for processing

    Args:
        image_bytes: Raw image bytes
        max_size: Maximum dimension (width or height)

    Returns:
        Resized image bytes
    """
    try:
        img = Image.open(BytesIO(image_bytes))

        # Check if resize needed
        if max(img.width, img.height) > max_size:
            # Calculate new size maintaining aspect ratio
            if img.width > img.height:
                new_width = max_size
                new_height = int(img.height * (max_size / img.width))
            else:
                new_height = max_size
                new_width = int(img.width * (max_size / img.height))

            # Resize
            img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # Convert back to bytes
            buffer = BytesIO()
            img_resized.save(buffer, format=img.format or 'PNG')
            return buffer.getvalue()

        return image_bytes

    except Exception as e:
        logger.error(f"Error resizing image: {str(e)}")
        return image_bytes


if __name__ == "__main__":
    # Test the image descriptor
    print("ImageDescriptor module loaded successfully")
    print("This module generates detailed descriptions of images for student learning")
