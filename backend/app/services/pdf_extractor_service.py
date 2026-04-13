"""
PDF Extractor Service - Extract specific pages from PDF files

This service provides functionality to extract individual pages from uploaded PDF files,
including text, images, tables, and formulas. Used by the chatbot to access original
source material for context.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)


class PDFExtractorService:
    """Service for extracting specific pages from PDF files"""

    def __init__(self):
        """Initialize PDF extractor service"""
        self.upload_dir = Path("data/uploads")
        logger.info("PDFExtractorService initialized")

    def extract_page(self, upload_id: str, page_number: int) -> Dict:
        """
        Extract specific page from PDF

        Args:
            upload_id: Upload ID of the PDF file
            page_number: Page number to extract (1-indexed)

        Returns:
            Dictionary containing:
            - page_number: Page number
            - text: Raw text from PDF
            - images: List of images with metadata
            - tables: List of tables
            - formulas: List of formulas
            - success: Whether extraction succeeded

        Raises:
            FileNotFoundError: If PDF file not found
            ValueError: If page number is invalid
        """
        try:
            # Get PDF file path
            pdf_path = self._get_pdf_path(upload_id)

            if not pdf_path.exists():
                logger.error(f"PDF file not found: {pdf_path}")
                raise FileNotFoundError(f"PDF file not found for upload_id: {upload_id}")

            # Check if processed data exists
            processed_data = self._load_processed_data(upload_id)

            if processed_data:
                # Extract from processed data
                page_data = self._extract_from_processed_data(processed_data, page_number)
                if page_data:
                    logger.info(f"Extracted page {page_number} from processed data for {upload_id}")
                    return page_data

            # Fallback: Extract directly from PDF
            logger.warning(f"Processed data not found, extracting directly from PDF: {pdf_path}")
            page_data = self._extract_from_pdf(pdf_path, page_number)

            return page_data

        except Exception as e:
            logger.error(f"Error extracting page {page_number} from {upload_id}: {str(e)}")
            return {
                "page_number": page_number,
                "text": "",
                "images": [],
                "tables": [],
                "formulas": [],
                "success": False,
                "error": str(e)
            }

    def _get_pdf_path(self, upload_id: str) -> Path:
        """Get PDF file path from upload_id"""
        pdf_path = self.upload_dir / f"{upload_id}.pdf"
        return pdf_path

    def _load_processed_data(self, upload_id: str) -> Optional[Dict]:
        """
        Load processed PDF data if available

        Checks for processed JSON file that contains extracted content
        """
        try:
            # Check for processed data file
            processed_file = self.upload_dir / f"{upload_id}_processed.json"

            if processed_file.exists():
                with open(processed_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info(f"Loaded processed data for {upload_id}")
                    return data

            return None

        except Exception as e:
            logger.warning(f"Could not load processed data for {upload_id}: {str(e)}")
            return None

    def _extract_from_processed_data(self, processed_data: Dict, page_number: int) -> Optional[Dict]:
        """
        Extract page from processed data

        Args:
            processed_data: Processed PDF data
            page_number: Page number to extract (1-indexed)

        Returns:
            Page data dictionary or None if not found
        """
        try:
            pages = processed_data.get('pages', [])

            # Find page by page number
            for page in pages:
                if page.get('page_number') == page_number:
                    # Extract relevant information
                    content_blocks = page.get('content_blocks', [])

                    # Separate by type
                    text_blocks = [
                        block.get('text', '')
                        for block in content_blocks
                        if block.get('type') in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
                    ]

                    images = [
                        {
                            'image_id': block.get('image_id', ''),
                            'ocr_text': block.get('ocr_text', ''),
                            'description': block.get('description', '')
                        }
                        for block in content_blocks
                        if block.get('type') == 'image'
                    ]

                    tables = [
                        {
                            'table_id': block.get('table_id', ''),
                            'data': block.get('data', []),
                            'markdown': block.get('markdown', '')
                        }
                        for block in content_blocks
                        if block.get('type') == 'table'
                    ]

                    formulas = [
                        block.get('text', '')
                        for block in content_blocks
                        if block.get('type') == 'formula'
                    ]

                    return {
                        'page_number': page_number,
                        'text': '\n\n'.join(text_blocks),
                        'images': images,
                        'tables': tables,
                        'formulas': formulas,
                        'success': True
                    }

            logger.warning(f"Page {page_number} not found in processed data")
            return None

        except Exception as e:
            logger.error(f"Error extracting from processed data: {str(e)}")
            return None

    def _extract_from_pdf(self, pdf_path: Path, page_number: int) -> Dict:
        """
        Extract page directly from PDF file

        This is a fallback method when processed data is not available.
        Uses pdfplumber for extraction.

        Args:
            pdf_path: Path to PDF file
            page_number: Page number to extract (1-indexed)

        Returns:
            Page data dictionary
        """
        try:
            import pdfplumber

            with pdfplumber.open(pdf_path) as pdf:
                # Check if page number is valid
                if page_number < 1 or page_number > len(pdf.pages):
                    raise ValueError(f"Invalid page number: {page_number}. PDF has {len(pdf.pages)} pages.")

                # Get page (pdfplumber uses 0-indexed)
                page = pdf.pages[page_number - 1]

                # Extract text
                text = page.extract_text() or ""

                # Extract tables
                tables = []
                extracted_tables = page.extract_tables()
                if extracted_tables:
                    for i, table in enumerate(extracted_tables):
                        tables.append({
                            'table_id': f"table_{page_number}_{i+1}",
                            'data': table,
                            'markdown': self._table_to_markdown(table)
                        })

                # Note: Direct image extraction from PDF is complex
                # For now, we'll note that images exist but not extract them
                images = []

                # Note: Formula extraction requires specialized tools
                formulas = []

                return {
                    'page_number': page_number,
                    'text': text,
                    'images': images,
                    'tables': tables,
                    'formulas': formulas,
                    'success': True,
                    'note': 'Extracted directly from PDF (limited metadata)'
                }

        except ImportError:
            logger.error("pdfplumber not installed. Cannot extract from PDF directly.")
            return {
                'page_number': page_number,
                'text': "",
                'images': [],
                'tables': [],
                'formulas': [],
                'success': False,
                'error': 'pdfplumber not installed'
            }
        except Exception as e:
            logger.error(f"Error extracting from PDF: {str(e)}")
            return {
                'page_number': page_number,
                'text': "",
                'images': [],
                'tables': [],
                'formulas': [],
                'success': False,
                'error': str(e)
            }

    def _table_to_markdown(self, table: List[List[str]]) -> str:
        """
        Convert table data to markdown format

        Args:
            table: 2D list of table cells

        Returns:
            Markdown formatted table string
        """
        if not table or len(table) == 0:
            return ""

        try:
            # Create markdown table
            lines = []

            # Header row
            header = table[0]
            lines.append("| " + " | ".join(str(cell or "") for cell in header) + " |")

            # Separator
            lines.append("| " + " | ".join("---" for _ in header) + " |")

            # Data rows
            for row in table[1:]:
                lines.append("| " + " | ".join(str(cell or "") for cell in row) + " |")

            return "\n".join(lines)

        except Exception as e:
            logger.error(f"Error converting table to markdown: {str(e)}")
            return ""

    def extract_multiple_pages(self, upload_id: str, page_numbers: List[int]) -> List[Dict]:
        """
        Extract multiple pages from PDF

        Args:
            upload_id: Upload ID of the PDF file
            page_numbers: List of page numbers to extract

        Returns:
            List of page data dictionaries
        """
        results = []

        for page_number in page_numbers:
            page_data = self.extract_page(upload_id, page_number)
            results.append(page_data)

        return results

    def get_page_count(self, upload_id: str) -> int:
        """
        Get total number of pages in PDF

        Args:
            upload_id: Upload ID of the PDF file

        Returns:
            Number of pages, or 0 if error
        """
        try:
            pdf_path = self._get_pdf_path(upload_id)

            if not pdf_path.exists():
                return 0

            # Try to get from processed data first
            processed_data = self._load_processed_data(upload_id)
            if processed_data:
                pages = processed_data.get('pages', [])
                return len(pages)

            # Fallback: Count from PDF
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                return len(pdf.pages)

        except Exception as e:
            logger.error(f"Error getting page count for {upload_id}: {str(e)}")
            return 0
