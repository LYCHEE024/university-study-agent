"""
PDF Processor Service - Extract text, images, and metadata from PDF files

This service provides two processing modes:
1. process_pdf() - Basic processing for compatibility
2. process_pdf_comprehensive() - Enhanced processing for 100% content coverage
"""
import fitz  # PyMuPDF
import pdfplumber  # For table extraction
from PIL import Image
import io
from pathlib import Path
from typing import Dict, List, Optional
import logging
import re

logger = logging.getLogger(__name__)


class PDFProcessor:
    """
    Process PDF files to extract text, images, and metadata.
    Output format matches PPTProcessor for compatibility.
    """
    
    def __init__(self, ocr_service=None):
        """
        Initialize PDF processor
        
        Args:
            ocr_service: Optional OCRService instance for image text extraction
        """
        self.ocr_service = ocr_service
        logger.info("PDF Processor initialized")
    
    def process_pdf(self, pdf_path: str) -> Dict:
        """
        Process PDF file and extract all content
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dict with structure matching PPTProcessor output:
            {
                'slides': [  # Pages normalized as slides
                    {
                        'slide_number': 1,
                        'title': 'Page 1',
                        'content': [...],
                        'images': [...]
                    }
                ],
                'summary': {
                    'total_slides': N,
                    'total_images': M,
                    'total_characters': X,
                    'language': 'en'
                }
            }
        """
        logger.info(f"Processing PDF: {pdf_path}")
        
        try:
            # Open PDF document
            doc = fitz.open(pdf_path)
            
            slides = []
            total_images = 0
            total_characters = 0
            all_text = ""
            
            # Process each page
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                logger.debug(f"Processing page {page_num + 1}/{len(doc)}")
                
                # Extract text from page
                page_text = self.extract_text_from_page(page)
                
                # Extract images from page
                page_images = self.extract_images_from_page(page, page_num + 1)
                total_images += len(page_images)
                
                # Build content items list
                content_items = []
                
                # Add text content
                if page_text.strip():
                    content_items.append({
                        "type": "text",
                        "content": page_text.strip()
                    })
                    total_characters += len(page_text)
                    all_text += page_text + "\n"
                
                # Add image items
                for img in page_images:
                    content_items.append(img)
                    if img.get('ocr_text'):
                        total_characters += len(img['ocr_text'])
                        all_text += img['ocr_text'] + "\n"
                
                # Create slide entry (page normalized as slide)
                slide = {
                    'slide_number': page_num + 1,
                    'title': f'Page {page_num + 1}',
                    'content': content_items,
                    'images': page_images
                }
                
                slides.append(slide)
            
            # Close document
            doc.close()
            
            # Detect language
            language = self.detect_language(all_text[:1000])
            
            # Build summary
            summary = {
                'total_slides': len(slides),
                'total_images': total_images,
                'total_characters': total_characters,
                'language': language
            }
            
            result = {
                'slides': slides,
                'summary': summary
            }
            
            logger.info(f"✅ PDF processed successfully")
            logger.info(f"  - Pages: {summary['total_slides']}")
            logger.info(f"  - Images: {summary['total_images']}")
            logger.info(f"  - Characters: {summary['total_characters']}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing PDF: {str(e)}")
            raise

    def process_pdf_comprehensive(self, pdf_path: str) -> Dict:
        """
        Process PDF with complete content extraction for 100% coverage

        Returns:
            {
                'pages': [
                    {
                        'page_number': 1,
                        'title': 'Page Title',
                        'content_blocks': [
                            {
                                'type': 'heading|paragraph|formula|list_item|image|table',
                                'text': '...',
                                'position': {'x': 100, 'y': 200}
                            },
                            ...
                        ],
                        'metadata': {
                            'has_images': True,
                            'has_formulas': True,
                            'text_length': 1500,
                            'technical_terms': ['term1', 'term2']
                        }
                    }
                ],
                'summary': {
                    'total_pages': 78,
                    'total_content_blocks': 500,
                    'total_images': 20,
                    'total_formulas': 15,
                    'total_tables': 10
                }
            }
        """
        logger.info(f"Processing PDF comprehensively: {pdf_path}")

        try:
            doc = fitz.open(pdf_path)
            pages = []

            for page_num in range(len(doc)):
                page = doc[page_num]

                logger.debug(f"Comprehensively processing page {page_num + 1}/{len(doc)}")

                # Extract structured content (pass pdf_path for table extraction)
                page_data = {
                    'page_number': page_num + 1,
                    'title': self._extract_page_title(page),
                    'content_blocks': self._extract_all_content_blocks(page, page_num + 1, pdf_path),
                    'metadata': self._analyze_page_metadata(page)
                }

                pages.append(page_data)

            doc.close()

            result = {
                'pages': pages,
                'summary': self._generate_summary(pages)
            }

            logger.info(f"✅ Comprehensive PDF processing complete")
            logger.info(f"  - Pages: {result['summary']['total_pages']}")
            logger.info(f"  - Content Blocks: {result['summary']['total_content_blocks']}")
            logger.info(f"  - Images: {result['summary']['total_images']}")
            logger.info(f"  - Formulas: {result['summary']['total_formulas']}")
            if 'total_tables' in result['summary']:
                logger.info(f"  - Tables: {result['summary']['total_tables']}")

            return result

        except Exception as e:
            logger.error(f"Error in comprehensive PDF processing: {str(e)}")
            raise

    def _extract_all_content_blocks(self, page, page_num: int, pdf_path: str) -> List[Dict]:
        """Extract ALL content in reading order including tables"""
        blocks = []

        # 1. Get text blocks with position
        text_dict = page.get_text("dict")
        for block in text_dict["blocks"]:
            if block["type"] == 0:  # Text block
                block_text = self._extract_block_text(block)
                if block_text.strip():
                    blocks.append({
                        'type': self._classify_block_type(block_text),
                        'text': block_text,
                        'position': {
                            'x': block['bbox'][0],
                            'y': block['bbox'][1]
                        }
                    })

        # 2. Get images with context
        images = page.get_images()
        for img_index, img_info in enumerate(images):
            try:
                xref = img_info[0]
                base_image = page.parent.extract_image(xref)

                # Get image position
                img_rects = page.get_image_rects(xref)
                if img_rects:
                    img_rect = img_rects[0]

                    # Get surrounding text context
                    context_before = self._get_text_before_image(page, img_rect)
                    context_after = self._get_text_after_image(page, img_rect)

                    # OCR the image
                    ocr_text = ""
                    if self.ocr_service:
                        try:
                            pil_image = Image.open(io.BytesIO(base_image["image"]))
                            ocr_text = self.ocr_service.extract_text_from_pil(pil_image)
                        except Exception as e:
                            logger.warning(f"OCR failed for image {img_index + 1}: {str(e)}")

                    blocks.append({
                        'type': 'image',
                        'image_index': img_index,
                        'image_data': base_image["image"],
                        'ocr_text': ocr_text,
                        'context_before': context_before,
                        'context_after': context_after,
                        'position': {
                            'x': img_rect.x0,
                            'y': img_rect.y0
                        }
                    })
            except Exception as e:
                logger.warning(f"Failed to process image {img_index + 1}: {str(e)}")
                continue

        # 3. Extract tables using pdfplumber
        tables = self._extract_tables_from_page(pdf_path, page_num)
        for table in tables:
            blocks.append(table)
            logger.debug(f"Added table {table['table_index'] + 1} to content blocks")

        # 4. Sort by position (reading order: top to bottom)
        blocks.sort(key=lambda b: b['position']['y'])

        return blocks

    def _extract_block_text(self, block: Dict) -> str:
        """Extract text from block"""
        text_parts = []
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text_parts.append(span.get("text", ""))
        return " ".join(text_parts)

    def _classify_block_type(self, text: str) -> str:
        """Classify text block type"""
        # Check for heading
        if len(text) < 100 and text.isupper():
            return 'heading'

        # Check for formula
        if self._contains_math_symbols(text):
            return 'formula'

        # Check for list item
        if text.strip().startswith(('•', '-', '1.', '2.', '3.', '4.', '5.', 'a)', 'b)', 'i)', 'ii)')):
            return 'list_item'

        # Default to paragraph
        return 'paragraph'

    def _contains_math_symbols(self, text: str) -> bool:
        """Detect mathematical content"""
        math_symbols = ['=', '≠', '≈', '∑', '∫', '√', 'α', 'β', 'γ', 'δ', 'ε', 'θ', 'λ', 'μ', 'π', 'σ', '±', '×', '÷', '∞']
        return any(symbol in text for symbol in math_symbols)

    def _get_text_before_image(self, page, img_rect, max_chars: int = 200) -> str:
        """Get text appearing before image"""
        # Extract text from area above image
        before_rect = fitz.Rect(0, 0, page.rect.width, img_rect.y0)
        text = page.get_text("text", clip=before_rect)

        # Get last N characters
        return text[-max_chars:].strip() if len(text) > max_chars else text.strip()

    def _get_text_after_image(self, page, img_rect, max_chars: int = 200) -> str:
        """Get text appearing after image"""
        # Extract text from area below image
        after_rect = fitz.Rect(0, img_rect.y1, page.rect.width, page.rect.height)
        text = page.get_text("text", clip=after_rect)

        # Get first N characters
        return text[:max_chars].strip() if len(text) > max_chars else text.strip()

    def _analyze_page_metadata(self, page) -> Dict:
        """Analyze page to extract metadata"""
        text = page.get_text()

        return {
            'has_images': len(page.get_images()) > 0,
            'has_formulas': self._contains_math_symbols(text),
            'text_length': len(text),
            'technical_terms': self._extract_technical_terms(text),
            'has_tables': self._detect_tables(page),
            'has_bullets': '•' in text or '-' in text
        }

    def _extract_technical_terms(self, text: str) -> List[str]:
        """Extract capitalized terms that might be technical"""
        words = text.split()
        terms = []

        for i, word in enumerate(words):
            # Skip first word of sentences
            if i > 0 and len(word) > 2 and word[0].isupper():
                clean_word = re.sub(r'[^\w\s]', '', word)
                if clean_word and clean_word not in ['The', 'This', 'That', 'These', 'Those', 'And', 'But', 'For', 'With']:
                    terms.append(clean_word)

        return list(set(terms))[:20]  # Top 20 unique terms

    def _detect_tables(self, page) -> bool:
        """Detect if page has tables"""
        # Simple heuristic: look for tab characters or multiple spaces
        text = page.get_text()
        return '\t' in text or '    ' in text

    def _extract_tables_from_page(self, pdf_path: str, page_num: int) -> List[Dict]:
        """
        Extract tables from a PDF page using pdfplumber

        Args:
            pdf_path: Path to PDF file
            page_num: Page number (1-indexed)

        Returns:
            List of table dictionaries with structured data
        """
        tables = []

        try:
            with pdfplumber.open(pdf_path) as pdf:
                # pdfplumber uses 0-indexed pages
                page = pdf.pages[page_num - 1]

                # Find table objects (with bbox information)
                table_objects = page.find_tables()

                if table_objects:
                    logger.debug(f"Found {len(table_objects)} table(s) on page {page_num}")

                    for table_idx, table_obj in enumerate(table_objects):
                        # Extract table data
                        table_data = table_obj.extract()

                        if table_data and len(table_data) > 0:
                            # Format table as markdown
                            markdown_table = self._format_table_as_markdown(table_data)

                            # Get table position from bbox
                            y_position = table_obj.bbox[1] if table_obj.bbox else 0

                            tables.append({
                                'type': 'table',
                                'table_index': table_idx,
                                'markdown': markdown_table,
                                'raw_data': table_data,
                                'rows': len(table_data),
                                'columns': len(table_data[0]) if table_data else 0,
                                'position': {
                                    'x': table_obj.bbox[0] if table_obj.bbox else 0,
                                    'y': y_position
                                }
                            })

                            logger.debug(f"Extracted table {table_idx + 1}: {len(table_data)} rows × {len(table_data[0]) if table_data else 0} columns")

        except Exception as e:
            logger.warning(f"Failed to extract tables from page {page_num}: {str(e)}")

        return tables

    def _format_table_as_markdown(self, table_data: List[List]) -> str:
        """
        Format table data as markdown table

        Args:
            table_data: 2D list of table cells

        Returns:
            Markdown formatted table string
        """
        if not table_data or len(table_data) == 0:
            return ""

        lines = []

        # Header row (first row)
        header = table_data[0]
        header_cells = [str(cell or '').strip() for cell in header]
        lines.append('| ' + ' | '.join(header_cells) + ' |')

        # Separator row
        lines.append('| ' + ' | '.join(['---'] * len(header)) + ' |')

        # Data rows
        for row in table_data[1:]:
            cells = [str(cell or '').strip() for cell in row]
            # Pad row if it has fewer columns than header
            while len(cells) < len(header):
                cells.append('')
            lines.append('| ' + ' | '.join(cells[:len(header)]) + ' |')

        return '\n'.join(lines)

    def _extract_page_title(self, page) -> str:
        """Extract page title (first line or largest text)"""
        text_dict = page.get_text("dict")

        # Try to find largest text (likely title)
        largest_size = 0
        title_text = ""

        for block in text_dict["blocks"]:
            if block["type"] == 0:  # Text block
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        size = span.get("size", 0)
                        if size > largest_size:
                            largest_size = size
                            title_text = span.get("text", "").strip()

        # Fallback to first line if no large text found
        if not title_text:
            full_text = page.get_text("text")
            lines = full_text.split('\n')
            if lines:
                title_text = lines[0].strip()

        # Limit title length
        if len(title_text) > 100:
            title_text = title_text[:100] + "..."

        return title_text or f"Page {page.number + 1}"

    def _generate_summary(self, pages: List[Dict]) -> Dict:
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
        total_tables = sum(
            1 for p in pages
            for block in p['content_blocks']
            if block['type'] == 'table'
        )

        return {
            'total_pages': len(pages),
            'total_content_blocks': total_blocks,
            'total_images': total_images,
            'total_formulas': total_formulas,
            'total_tables': total_tables
        }

    def extract_text_from_page(self, page) -> str:
        """
        Extract text content from PDF page
        
        Args:
            page: PyMuPDF page object
            
        Returns:
            Extracted text as string
        """
        try:
            # Extract text with layout preservation
            text = page.get_text("text")
            return text
        except Exception as e:
            logger.warning(f"Failed to extract text from page: {str(e)}")
            return ""
    
    def extract_images_from_page(self, page, page_num: int) -> List[Dict]:
        """
        Extract embedded images from PDF page and OCR them
        
        Args:
            page: PyMuPDF page object
            page_num: Page number for reference
            
        Returns:
            List of image dictionaries with OCR text
        """
        images = []
        
        try:
            # Get list of images on page
            image_list = page.get_images()
            
            for img_index, img_info in enumerate(image_list):
                try:
                    # Get image XREF
                    xref = img_info[0]
                    
                    # Extract image
                    base_image = page.parent.extract_image(xref)
                    image_bytes = base_image["image"]
                    
                    # Convert to PIL Image
                    pil_image = Image.open(io.BytesIO(image_bytes))
                    
                    # Create image item
                    image_item = {
                        "type": "image",
                        "content": f"[Image {img_index + 1} on Page {page_num}]",
                        "image_index": img_index,
                        "ocr_text": ""
                    }
                    
                    # Run OCR if service available
                    if self.ocr_service:
                        try:
                            ocr_text = self.ocr_service.extract_text_from_pil(
                                pil_image,
                                language='mixed',
                                preprocess=True
                            )
                            
                            if ocr_text.strip():
                                image_item["ocr_text"] = ocr_text.strip()
                                image_item["content"] = f"[Image {img_index + 1}: {ocr_text[:50]}...]"
                                logger.debug(f"OCR extracted {len(ocr_text)} chars from image {img_index + 1}")
                        except Exception as e:
                            logger.warning(f"OCR failed for image {img_index + 1}: {str(e)}")
                    
                    images.append(image_item)
                    
                except Exception as e:
                    logger.warning(f"Failed to extract image {img_index + 1}: {str(e)}")
                    continue
            
        except Exception as e:
            logger.warning(f"Failed to get image list from page: {str(e)}")
        
        return images
    
    def detect_language(self, text: str) -> str:
        """
        Simple language detection based on character composition
        
        Args:
            text: Sample text to analyze
            
        Returns:
            Language code ('en' or 'zh')
        """
        if not text:
            return 'en'
        
        # Count Chinese characters
        chinese_chars = sum(1 for char in text if '\u4e00' <= char <= '\u9fff')
        total_chars = len(text.strip())
        
        if total_chars == 0:
            return 'en'
        
        # If more than 20% Chinese characters, consider it Chinese
        if chinese_chars / total_chars > 0.2:
            return 'zh'
        else:
            return 'en'
    
    def get_pdf_metadata(self, pdf_path: str) -> Dict:
        """
        Extract PDF metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with metadata
        """
        try:
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            doc.close()
            
            return {
                'title': metadata.get('title', ''),
                'author': metadata.get('author', ''),
                'subject': metadata.get('subject', ''),
                'creator': metadata.get('creator', ''),
                'producer': metadata.get('producer', ''),
                'creation_date': metadata.get('creationDate', ''),
                'modification_date': metadata.get('modDate', '')
            }
        except Exception as e:
            logger.warning(f"Failed to extract metadata: {str(e)}")
            return {}


if __name__ == "__main__":
    # Test PDF processor
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python pdf_processor.py <pdf_file>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    # Initialize processor
    processor = PDFProcessor()
    
    # Process PDF
    result = processor.process_pdf(pdf_path)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"PDF Processing Results")
    print(f"{'='*60}")
    print(f"Total Pages: {result['summary']['total_slides']}")
    print(f"Total Images: {result['summary']['total_images']}")
    print(f"Total Characters: {result['summary']['total_characters']}")
    print(f"Language: {result['summary']['language']}")
    print(f"{'='*60}\n")
