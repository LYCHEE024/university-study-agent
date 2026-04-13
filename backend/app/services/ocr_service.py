"""
OCR Service - Extracts text from images using Tesseract
"""
import pytesseract
from PIL import Image
import numpy as np
import cv2
from pathlib import Path
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class OCRService:
    """
    Service for extracting text from images using OCR

    Supports:
    - English and Chinese text
    - Image preprocessing for better accuracy
    - Confidence scores
    - Multiple OCR modes
    """

    def __init__(self, tesseract_cmd: Optional[str] = None):
        """
        Initialize OCR service

        Args:
            tesseract_cmd: Path to tesseract executable (optional)
        """
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

        self.supported_languages = {
            'en': 'eng',      # English
            'zh': 'chi_sim', # Simplified Chinese
            'mixed': 'eng+chi_sim'  # Both
        }

        logger.info("OCR service initialized")

    def preprocess_image(self, image: Image.Image, enhance: bool = True) -> Image.Image:
        """
        Preprocess image for better OCR accuracy

        Args:
            image: PIL Image object
            enhance: Whether to apply enhancement

        Returns:
            Preprocessed PIL Image
        """
        # Convert PIL to numpy array
        img_array = np.array(image)

        # Convert to grayscale if not already
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array

        if enhance:
            # Apply thresholding to get binary image
            # Using Otsu's method for automatic threshold
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            # Denoise
            denoised = cv2.fastNlMeansDenoising(binary, None, 10, 7, 21)

            # Convert back to PIL
            processed_image = Image.fromarray(denoised)
        else:
            processed_image = Image.fromarray(gray)

        return processed_image

    def extract_text(
        self,
        image_path: str,
        language: str = 'en',
        preprocess: bool = True,
        get_confidence: bool = False
    ) -> Dict:
        """
        Extract text from image using OCR

        Args:
            image_path: Path to image file
            language: Language code ('en', 'zh', 'mixed')
            preprocess: Whether to preprocess image
            get_confidence: Whether to return confidence scores

        Returns:
            Dict with extracted text and metadata
        """
        try:
            # Load image
            image = Image.open(image_path)

            # Preprocess if requested
            if preprocess:
                image = self.preprocess_image(image)

            # Get language code for Tesseract
            lang_code = self.supported_languages.get(language, 'eng')

            # Extract text
            if get_confidence:
                # Get detailed data with confidence
                data = pytesseract.image_to_data(
                    image,
                    lang=lang_code,
                    output_type=pytesseract.Output.DICT
                )

                # Filter out low confidence results
                text_items = []
                confidences = []

                for i, text in enumerate(data['text']):
                    if text.strip():
                        conf = int(data['conf'][i])
                        if conf > 0:  # Filter out -1 (no confidence)
                            text_items.append(text)
                            confidences.append(conf)

                extracted_text = ' '.join(text_items)
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0

                result = {
                    'text': extracted_text,
                    'confidence': avg_confidence,
                    'word_count': len(text_items),
                    'language': language,
                    'preprocessed': preprocess
                }
            else:
                # Simple text extraction
                extracted_text = pytesseract.image_to_string(image, lang=lang_code)

                result = {
                    'text': extracted_text.strip(),
                    'language': language,
                    'preprocessed': preprocess
                }

            logger.info(f"OCR extracted {len(result['text'])} characters from {Path(image_path).name}")
            return result

        except Exception as e:
            logger.error(f"OCR failed for {image_path}: {str(e)}")
            return {
                'text': '',
                'error': str(e),
                'language': language
            }

    def extract_text_from_pil(
        self,
        image: Image.Image,
        language: str = 'en',
        preprocess: bool = True
    ) -> str:
        """
        Extract text from PIL Image object

        Args:
            image: PIL Image object
            language: Language code
            preprocess: Whether to preprocess

        Returns:
            Extracted text
        """
        try:
            if preprocess:
                image = self.preprocess_image(image)

            lang_code = self.supported_languages.get(language, 'eng')
            text = pytesseract.image_to_string(image, lang=lang_code)

            return text.strip()

        except Exception as e:
            logger.error(f"OCR failed: {str(e)}")
            return ""

    def detect_language(self, image_path: str) -> str:
        """
        Detect language in image

        Args:
            image_path: Path to image

        Returns:
            Detected language code
        """
        try:
            image = Image.open(image_path)

            # Try English first
            text_en = pytesseract.image_to_string(image, lang='eng')

            # Try Chinese
            text_zh = pytesseract.image_to_string(image, lang='chi_sim')

            # Simple heuristic: longer result is likely the correct language
            if len(text_zh.strip()) > len(text_en.strip()) * 1.5:
                return 'zh'
            elif len(text_en.strip()) > len(text_zh.strip()) * 1.5:
                return 'en'
            else:
                return 'mixed'

        except Exception as e:
            logger.warning(f"Language detection failed: {str(e)}")
            return 'en'

    def batch_extract(
        self,
        image_paths: List[str],
        language: str = 'en',
        preprocess: bool = True
    ) -> List[Dict]:
        """
        Extract text from multiple images

        Args:
            image_paths: List of image paths
            language: Language code
            preprocess: Whether to preprocess

        Returns:
            List of extraction results
        """
        results = []

        for img_path in image_paths:
            result = self.extract_text(img_path, language, preprocess, get_confidence=True)
            result['image_path'] = img_path
            results.append(result)

        logger.info(f"Batch OCR completed: {len(results)} images processed")
        return results

    def check_tesseract_installed(self) -> bool:
        """
        Check if Tesseract is properly installed

        Returns:
            True if installed, False otherwise
        """
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
            return True
        except Exception as e:
            logger.error(f"Tesseract not found: {str(e)}")
            return False

    def get_available_languages(self) -> List[str]:
        """
        Get list of available Tesseract languages

        Returns:
            List of language codes
        """
        try:
            langs = pytesseract.get_languages()
            logger.info(f"Available Tesseract languages: {langs}")
            return langs
        except Exception as e:
            logger.error(f"Failed to get languages: {str(e)}")
            return []
