"""Core module initialization"""

from .screenshot import ScreenshotSelector, capture_screen_region
from .ocr import OCRProcessor
from .translator import Translator
from .rephraser import Rephraser

__all__ = [
    'ScreenshotSelector',
    'capture_screen_region',
    'OCRProcessor',
    'Translator',
    'Rephraser'
]
