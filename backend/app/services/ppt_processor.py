"""
PPT Processing Service - Extracts text and images from PowerPoint files

This service provides two processing modes:
1. process_ppt() - Basic processing for compatibility
2. process_ppt_comprehensive() - Enhanced processing for 100% content coverage
"""
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.shapes import PP_PLACEHOLDER
from typing import Dict, List, Optional
import io
from PIL import Image
import logging
import re

logger = logging.getLogger(__name__)


class PPTProcessor:
    """Handle PowerPoint file processing"""

    def __init__(self, ocr_service=None):
        """
        Initialize PPT processor

        Args:
            ocr_service: Optional OCR service for extracting text from images
        """
        self.supported_extensions = ['.ppt', '.pptx']
        self.ocr_service = ocr_service

    def extract_text_from_shape(self, shape) -> str:
        """
        Extract text from a shape object

        Args:
            shape: PowerPoint shape object

        Returns:
            Extracted text
        """
        if not shape.has_text_frame:
            return ""

        text_parts = []
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                if run.text.strip():
                    text_parts.append(run.text)

        return " ".join(text_parts)

    def extract_text_from_slide(self, slide, slide_number: int) -> Dict:
        """
        Extract text from a single slide

        Args:
            slide: PowerPoint slide object
            slide_number: Slide number (1-indexed)

        Returns:
            Dict with slide data
        """
        slide_data = {
            "slide_number": slide_number,
            "title": "",
            "content": [],
            "notes": "",
            "has_images": False,
            "image_count": 0
        }

        # Extract title
        if slide.shapes.title:
            slide_data["title"] = slide.shapes.title.text.strip()

        # Extract content from all shapes
        content_items = []
        image_count = 0

        for shape in slide.shapes:
            # Skip title shape (already processed)
            if shape == slide.shapes.title:
                continue

            # Extract text
            if shape.has_text_frame:
                text = self.extract_text_from_shape(shape)
                if text:
                    content_items.append({
                        "type": "text",
                        "content": text,
                        "shape_type": str(shape.shape_type)
                    })

            # Check for images
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                image_count += 1

                # Prepare image metadata
                image_item = {
                    "type": "image",
                    "content": f"[Image {image_count}]",
                    "shape_index": len(content_items),
                    "ocr_text": ""
                }

                # Extract OCR text if OCR service is available
                if self.ocr_service:
                    try:
                        # Get image data
                        image = shape.image
                        image_bytes = image.blob

                        # Convert to PIL Image
                        pil_image = Image.open(io.BytesIO(image_bytes))

                        # Extract text using OCR
                        ocr_text = self.ocr_service.extract_text_from_pil(
                            pil_image,
                            language='mixed',
                            preprocess=True
                        )

                        if ocr_text.strip():
                            image_item["ocr_text"] = ocr_text.strip()
                            image_item["content"] = f"[Image {image_count}: {ocr_text[:50]}...]" if len(ocr_text) > 50 else f"[Image {image_count}: {ocr_text}]"
                            logger.info(f"Extracted {len(ocr_text)} characters from image {image_count} on slide {slide_number}")

                    except Exception as e:
                        logger.warning(f"OCR failed for image {image_count} on slide {slide_number}: {str(e)}")

                content_items.append(image_item)

            # Handle tables
            if shape.has_table:
                table_text = self.extract_table_text(shape.table)
                if table_text:
                    content_items.append({
                        "type": "table",
                        "content": table_text
                    })

        slide_data["content"] = content_items
        slide_data["has_images"] = image_count > 0
        slide_data["image_count"] = image_count

        # Extract notes
        if slide.has_notes_slide:
            notes_slide = slide.notes_slide
            if notes_slide.notes_text_frame:
                slide_data["notes"] = notes_slide.notes_text_frame.text.strip()

        return slide_data

    def extract_table_text(self, table) -> str:
        """
        Extract text from a table

        Args:
            table: PowerPoint table object

        Returns:
            Formatted table text
        """
        rows = []
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cells.append(cell.text.strip())
            rows.append(" | ".join(cells))

        return "\n".join(rows)

    def extract_text(self, file_path: str) -> Dict:
        """
        Extract text from PPT slides

        Args:
            file_path: Path to PPT file

        Returns:
            Dict with slides and extracted text
        """
        try:
            # Convert legacy .ppt to .pptx using LibreOffice if needed
            if str(file_path).endswith('.ppt'):
                import subprocess, tempfile, os as _os
                tmp_dir = tempfile.mkdtemp()
                try:
                    subprocess.run(
                        ['libreoffice', '--headless', '--convert-to', 'pptx', '--outdir', tmp_dir, str(file_path)],
                        check=True, capture_output=True, timeout=120
                    )
                    converted = _os.path.join(tmp_dir, _os.path.basename(str(file_path)).replace('.ppt', '.pptx'))
                    if _os.path.exists(converted):
                        logger.info(f"Converted .ppt to .pptx: {converted}")
                        file_path = converted
                except Exception as conv_err:
                    logger.warning(f"LibreOffice .ppt conversion failed: {conv_err}")
                    raise ValueError(f"Failed to extract text: {conv_err}")

            presentation = Presentation(file_path)
            slides_data = []

            logger.info(f"Processing {len(presentation.slides)} slides from {file_path}")

            for slide_num, slide in enumerate(presentation.slides, start=1):
                slide_data = self.extract_text_from_slide(slide, slide_num)
                slides_data.append(slide_data)

                logger.debug(
                    f"Slide {slide_num}: Title='{slide_data['title']}', "
                    f"Content items={len(slide_data['content'])}, "
                    f"Images={slide_data['image_count']}"
                )

            # Generate summary
            total_text_length = sum(
                len(slide['title']) + sum(
                    len(item['content']) for item in slide['content']
                    if item['type'] == 'text'
                )
                for slide in slides_data
            )

            total_images = sum(slide['image_count'] for slide in slides_data)

            return {
                "slides": slides_data,
                "summary": {
                    "total_slides": len(slides_data),
                    "total_text_length": total_text_length,
                    "total_images": total_images,
                    "slides_with_titles": sum(1 for s in slides_data if s['title']),
                    "slides_with_notes": sum(1 for s in slides_data if s['notes'])
                }
            }

        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise Exception(f"Failed to extract text: {str(e)}")

    def extract_images(self, file_path: str, output_dir: str) -> List[Dict]:
        """
        Extract images from PPT slides

        Args:
            file_path: Path to PPT file
            output_dir: Directory to save extracted images

        Returns:
            List of image data with context
        """
        try:
            presentation = Presentation(file_path)
            images_data = []
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            logger.info(f"Extracting images from {file_path}")

            for slide_num, slide in enumerate(presentation.slides, start=1):
                image_num = 0

                for shape in slide.shapes:
                    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                        image_num += 1

                        try:
                            # Get image
                            image = shape.image
                            image_bytes = image.blob

                            # Generate filename
                            ext = image.ext
                            filename = f"slide{slide_num}_image{image_num}.{ext}"
                            image_path = output_path / filename

                            # Save image
                            with open(image_path, 'wb') as f:
                                f.write(image_bytes)

                            # Store metadata
                            images_data.append({
                                "slide_number": slide_num,
                                "image_number": image_num,
                                "filename": filename,
                                "path": str(image_path),
                                "format": ext,
                                "size": len(image_bytes),
                                "context": {
                                    "slide_title": slide.shapes.title.text if slide.shapes.title else "",
                                    "position": "slide_content"
                                }
                            })

                            logger.debug(f"Extracted image: {filename} ({len(image_bytes)} bytes)")

                        except Exception as e:
                            logger.warning(f"Failed to extract image {image_num} from slide {slide_num}: {str(e)}")

            logger.info(f"Extracted {len(images_data)} images total")
            return images_data

        except Exception as e:
            logger.error(f"Error extracting images from {file_path}: {str(e)}")
            raise Exception(f"Failed to extract images: {str(e)}")

    def detect_language(self, text: str) -> str:
        """
        Detect language of text (simple heuristic)

        Args:
            text: Text to analyze

        Returns:
            Language code ('en', 'zh', or 'mixed')
        """
        if not text:
            return "en"

        # Count Chinese characters
        chinese_chars = sum(1 for char in text if '\u4e00' <= char <= '\u9fff')
        total_chars = len(text.replace(" ", ""))

        if total_chars == 0:
            return "en"

        chinese_ratio = chinese_chars / total_chars

        if chinese_ratio > 0.5:
            return "zh"
        elif chinese_ratio > 0.1:
            return "mixed"
        else:
            return "en"

    def extract_example_questions(self, slides_data: List[Dict]) -> List[Dict]:
        """
        Identify potential example questions from slides

        Args:
            slides_data: List of slide data

        Returns:
            List of identified questions
        """
        questions = []
        question_indicators = [
            "question", "問題", "问题",
            "example", "例子", "例題",
            "practice", "練習", "练习",
            "quiz", "測驗", "测验",
            "?", "？"
        ]

        for slide in slides_data:
            slide_num = slide['slide_number']

            # Check title
            title = slide['title'].lower()
            if any(indicator in title for indicator in question_indicators):
                # This slide likely contains questions
                for item in slide['content']:
                    if item['type'] == 'text' and ('?' in item['content'] or '？' in item['content']):
                        questions.append({
                            "slide_number": slide_num,
                            "question_text": item['content'],
                            "context": slide['title']
                        })

            # Check content
            for item in slide['content']:
                if item['type'] == 'text':
                    text = item['content']
                    if ('?' in text or '？' in text) and len(text) > 10:
                        questions.append({
                            "slide_number": slide_num,
                            "question_text": text,
                            "context": slide['title']
                        })

        logger.info(f"Found {len(questions)} potential example questions")
        return questions

    def process_file(self, file_path: str, extract_images: bool = True) -> Dict:
        """
        Full processing of PPT file

        Args:
            file_path: Path to PPT file
            extract_images: Whether to extract images

        Returns:
            Complete extracted data
        """
        logger.info(f"Starting full processing of {file_path}")

        # Extract text
        text_data = self.extract_text(file_path)

        # Detect language
        all_text = " ".join([
            slide['title'] + " " +
            " ".join(item['content'] for item in slide['content'] if item['type'] == 'text')
            for slide in text_data['slides']
        ])
        language = self.detect_language(all_text)

        # Extract example questions
        example_questions = self.extract_example_questions(text_data['slides'])

        result = {
            "text": text_data,
            "language": language,
            "example_questions": example_questions,
            "status": "completed"
        }

        # Extract images if requested
        if extract_images and text_data['summary']['total_images'] > 0:
            try:
                image_dir = Path(file_path).parent / "extracted_images"
                images_data = self.extract_images(file_path, str(image_dir))
                result["images"] = images_data
            except Exception as e:
                logger.warning(f"Image extraction failed, continuing without images: {str(e)}")
                result["images"] = []
        else:
            result["images"] = []

        logger.info(f"Processing complete: {text_data['summary']['total_slides']} slides, "
                   f"{len(result.get('images', []))} images, language={language}")

        return result

    def process_ppt(self, file_path: str) -> Dict:
        """
        Wrapper method for backward compatibility
        Processes PPT and returns normalized format matching PDFProcessor output

        Returns:
            {
                'slides': [...],
                'summary': {...}
            }
        """
        logger.info(f"Processing PPT: {file_path}")

        try:
            # Extract text using existing method
            text_data = self.extract_text(file_path)

            # Detect language
            all_text = " ".join([
                slide['title'] + " " +
                " ".join(item['content'] for item in slide['content'] if item['type'] == 'text')
                for slide in text_data['slides']
            ])
            language = self.detect_language(all_text[:1000])

            # Build normalized slides
            slides = []
            for slide_data in text_data['slides']:
                # Extract images from this slide
                slide_images = [item for item in slide_data['content'] if item['type'] == 'image']

                slides.append({
                    'slide_number': slide_data['slide_number'],
                    'title': slide_data['title'],
                    'content': slide_data['content'],
                    'images': slide_images
                })

            # Build summary
            summary = {
                'total_slides': len(slides),
                'total_images': text_data['summary']['total_images'],
                'total_characters': text_data['summary']['total_text_length'],
                'language': language
            }

            result = {
                'slides': slides,
                'summary': summary
            }

            logger.info(f"✅ PPT processed successfully")
            logger.info(f"  - Slides: {summary['total_slides']}")
            logger.info(f"  - Images: {summary['total_images']}")
            logger.info(f"  - Characters: {summary['total_characters']}")

            return result

        except Exception as e:
            logger.error(f"Error processing PPT: {str(e)}")
            raise

    def process_ppt_comprehensive(self, ppt_path: str) -> Dict:
        """
        Process PPT with complete content extraction for 100% coverage
        Similar structure to PDF processor output

        Returns:
            {
                'pages': [  # Slides normalized as pages
                    {
                        'page_number': 1,
                        'title': 'Slide Title',
                        'content_blocks': [...],
                        'metadata': {...}
                    }
                ],
                'summary': {...}
            }
        """
        logger.info(f"Processing PPT comprehensively: {ppt_path}")

        try:
            # Convert legacy .ppt to .pptx using LibreOffice if needed
            if str(ppt_path).endswith('.ppt'):
                import subprocess, tempfile, os as _os
                tmp_dir = tempfile.mkdtemp()
                try:
                    subprocess.run(
                        ['libreoffice', '--headless', '--convert-to', 'pptx', '--outdir', tmp_dir, str(ppt_path)],
                        check=True, capture_output=True, timeout=120
                    )
                    converted = _os.path.join(tmp_dir, _os.path.basename(str(ppt_path)).replace('.ppt', '.pptx'))
                    if _os.path.exists(converted):
                        logger.info(f"Converted .ppt to .pptx: {converted}")
                        ppt_path = converted
                except Exception as conv_err:
                    logger.warning(f"LibreOffice .ppt conversion failed: {conv_err}")
                    raise ValueError(f"Failed to convert .ppt file: {conv_err}")

            prs = Presentation(ppt_path)
            pages = []

            for slide_num, slide in enumerate(prs.slides, 1):
                logger.debug(f"Comprehensively processing slide {slide_num}/{len(prs.slides)}")

                slide_data = {
                    'page_number': slide_num,
                    'title': self._extract_slide_title(slide),
                    'content_blocks': self._extract_all_slide_elements(slide, slide_num),
                    'metadata': self._analyze_slide_metadata(slide)
                }

                # Add speaker notes if present
                if slide.has_notes_slide:
                    notes_text = slide.notes_slide.notes_text_frame.text if slide.notes_slide.notes_text_frame else ""
                    if notes_text.strip():
                        slide_data['speaker_notes'] = notes_text.strip()

                pages.append(slide_data)

            result = {
                'pages': pages,
                'summary': self._generate_ppt_summary(pages)
            }

            logger.info(f"✅ Comprehensive PPT processing complete")
            logger.info(f"  - Slides: {result['summary']['total_pages']}")
            logger.info(f"  - Content Blocks: {result['summary']['total_content_blocks']}")
            logger.info(f"  - Images: {result['summary']['total_images']}")

            return result

        except Exception as e:
            logger.error(f"Error in comprehensive PPT processing: {str(e)}")
            raise

    def _extract_slide_title(self, slide) -> str:
        """Extract slide title"""
        if slide.shapes.title:
            return slide.shapes.title.text.strip()
        return ""

    def _extract_all_slide_elements(self, slide, slide_num: int) -> List[Dict]:
        """Extract ALL elements from slide in order"""
        elements = []

        # Process each shape in slide
        for shape in slide.shapes:
            # Skip title (processed separately)
            if shape == slide.shapes.title:
                continue

            if shape.has_text_frame:
                # Text element
                text = shape.text.strip()
                if text:
                    element_type = self._classify_ppt_text_element(shape, text)
                    elements.append({
                        'type': element_type,
                        'text': text,
                        'position': {
                            'left': shape.left,
                            'top': shape.top
                        }
                    })

            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                # Image element
                image = shape.image
                image_bytes = image.blob

                # OCR if service available
                ocr_text = ""
                if self.ocr_service:
                    try:
                        pil_image = Image.open(io.BytesIO(image_bytes))
                        ocr_text = self.ocr_service.extract_text_from_pil(pil_image)
                    except Exception as e:
                        logger.warning(f"OCR failed for image on slide {slide_num}: {str(e)}")

                # Get context (previous text elements)
                context_before = self._get_previous_ppt_text(elements)

                elements.append({
                    'type': 'image',
                    'image_data': image_bytes,
                    'ocr_text': ocr_text,
                    'context_before': context_before,
                    'position': {
                        'left': shape.left,
                        'top': shape.top
                    }
                })

            elif shape.has_table:
                # Table element
                table_data = self.extract_table_text(shape.table)
                elements.append({
                    'type': 'table',
                    'text': table_data,
                    'position': {
                        'left': shape.left,
                        'top': shape.top
                    }
                })

        # Sort by vertical position (reading order)
        elements.sort(key=lambda e: e['position']['top'])

        return elements

    def _classify_ppt_text_element(self, shape, text: str) -> str:
        """Classify PPT text element type"""
        # Check if it's a title or subtitle placeholder
        if shape.is_placeholder:
            try:
                ph_type = shape.placeholder_format.type
                if ph_type == PP_PLACEHOLDER.TITLE:
                    return 'title'
                elif ph_type == PP_PLACEHOLDER.SUBTITLE:
                    return 'subtitle'
            except:
                pass

        # Check for bullet points
        if text.startswith(('•', '-', '○', '■')):
            return 'bullet'

        # Check for formula
        if self._contains_math_symbols(text):
            return 'formula'

        # Check for list item numbers
        if re.match(r'^\d+[\.\)]\s', text):
            return 'list_item'

        return 'paragraph'

    def _contains_math_symbols(self, text: str) -> bool:
        """Detect mathematical content"""
        math_symbols = ['=', '≠', '≈', '∑', '∫', '√', 'α', 'β', 'γ', 'δ', 'θ', 'λ', '±', '×', '÷']
        return any(symbol in text for symbol in math_symbols)

    def _get_previous_ppt_text(self, elements: List[Dict], max_chars: int = 200) -> str:
        """Get previous text elements as context"""
        text_parts = []
        for elem in reversed(elements):
            if elem['type'] in ['paragraph', 'bullet', 'list_item', 'title', 'subtitle']:
                text_parts.insert(0, elem.get('text', ''))

        combined = ' '.join(text_parts)
        return combined[-max_chars:] if len(combined) > max_chars else combined

    def _analyze_slide_metadata(self, slide) -> Dict:
        """Analyze slide to extract metadata"""
        # Collect all text
        all_text = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                all_text.append(shape.text)

        combined_text = ' '.join(all_text)

        # Count images
        image_count = sum(1 for shape in slide.shapes if shape.shape_type == MSO_SHAPE_TYPE.PICTURE)

        return {
            'has_images': image_count > 0,
            'has_formulas': self._contains_math_symbols(combined_text),
            'text_length': len(combined_text),
            'technical_terms': self._extract_ppt_technical_terms(combined_text),
            'has_tables': any(shape.has_table for shape in slide.shapes),
            'has_bullets': '•' in combined_text or '-' in combined_text
        }

    def _extract_ppt_technical_terms(self, text: str) -> List[str]:
        """Extract capitalized terms that might be technical"""
        words = text.split()
        terms = []

        for i, word in enumerate(words):
            if i > 0 and len(word) > 2 and word[0].isupper():
                clean_word = re.sub(r'[^\w\s]', '', word)
                if clean_word and clean_word not in ['The', 'This', 'That', 'These', 'Those', 'And', 'But', 'For', 'With']:
                    terms.append(clean_word)

        return list(set(terms))[:20]  # Top 20 unique terms

    def _generate_ppt_summary(self, pages: List[Dict]) -> Dict:
        """Generate summary statistics"""
        total_blocks = sum(len(p['content_blocks']) for p in pages)
        total_images = sum(
            1 for p in pages
            for block in p['content_blocks']
            if block['type'] == 'image'
        )
        total_formulas = sum(
            1 for p in pages
            for block in p['content_blocks']
            if block['type'] == 'formula'
        )

        return {
            'total_pages': len(pages),
            'total_content_blocks': total_blocks,
            'total_images': total_images,
            'total_formulas': total_formulas
        }
