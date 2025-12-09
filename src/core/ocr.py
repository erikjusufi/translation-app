"""
OCR (Optical Character Recognition) module
Handles text extraction from images
"""
import pytesseract # type: ignore
from PIL import Image # type: ignore
from typing import Optional, List


class OCRProcessor:
    """Process images and extract text using Tesseract OCR"""
    
    def __init__(self, languages: Optional[List[str]] = None):
        """
        Initialize OCR processor
        
        Args:
            languages: List of language codes (e.g., ['eng', 'deu', 'hrv'])
        """
        self.languages = languages or ['eng', 'deu', 'hrv']
        self.lang_string = '+'.join(self.languages)
    
    def extract_text(self, image_path: str) -> str:
        """
        Extract text from an image file
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Extracted text as string
        """
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image, lang=self.lang_string)
            return text.strip()
        except Exception as e:
            raise Exception(f"OCR failed: {str(e)}")
    
    def extract_text_from_image(self, image: Image.Image) -> str:
        """
        Extract text from a PIL Image object
        
        Args:
            image: PIL Image object
            
        Returns:
            Extracted text as string
        """
        try:
            text = pytesseract.image_to_string(image, lang=self.lang_string)
            return text.strip()
        except Exception as e:
            raise Exception(f"OCR failed: {str(e)}")
    
    def set_languages(self, languages: List[str]):
        """
        Update the languages for OCR
        
        Args:
            languages: List of language codes
        """
        self.languages = languages
        self.lang_string = '+'.join(languages)
    
    def get_available_languages(self) -> List[str]:
        """
        Get list of available Tesseract languages
        
        Returns:
            List of available language codes
        """
        try:
            langs = pytesseract.get_languages()
            return langs
        except Exception:
            return self.languages
