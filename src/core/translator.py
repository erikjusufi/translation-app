"""
Multi-backend translation module.
Supports: Argos Translate, MarianMT (Hugging Face Transformers), and more.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional, List
import os


# ============================================================
# Language Detection (shared across backends)
# ============================================================

try:
    from langdetect import detect as ld_detect  # type: ignore
    from langdetect.lang_detect_exception import LangDetectException  # type: ignore
    _LANGDETECT_AVAILABLE = True
except Exception:
    ld_detect = None
    _LANGDETECT_AVAILABLE = False
    class LangDetectException(Exception):
        pass


LANG_NAMES: Dict[str, str] = {
    'en': 'English',
    'de': 'German',
    'it': 'Italian',
    'hr': 'Croatian',
}

# Croatian fallback languages (in order of preference)
# These are mutually intelligible South Slavic languages
CROATIAN_FALLBACKS = ['sr', 'bs', 'sl']  # Serbian, Bosnian, Slovenian


def detect_language(text: str) -> Optional[str]:
    """Detect language code ('en','de','it','hr') from text."""
    cleaned = (text or '').strip()
    if not cleaned:
        return None
    
    if _LANGDETECT_AVAILABLE and ld_detect is not None:
        try:
            code = ld_detect(cleaned)
            if code in ('en', 'de', 'it', 'hr'):
                return code
            # Map similar languages to Croatian
            if code in ('sr', 'bs', 'sl'):
                return 'hr'
        except LangDetectException:
            pass
    
    # Fallback heuristic
    lower = cleaned.lower()
    if any(w in lower for w in [' der ', ' und ', ' ist ', ' nicht ', ' ein ']):
        return 'de'
    if any(w in lower for w in [' the ', ' and ', ' is ', ' not ', ' a ']):
        return 'en'
    if any(w in lower for w in [' il ', ' la ', ' lo ', ' gli ', ' uno ', ' una ', ' non ']):
        return 'it'
    # Croatian/Serbian/Bosnian heuristics
    if any(w in lower for w in [' je ', ' i ', ' u ', ' na ', ' da ', ' se ', ' su ', ' za ']):
        return 'hr'
    return None


# ============================================================
# Base Backend Interface
# ============================================================

class TranslationBackend(ABC):
    """Abstract base class for translation backends"""
    
    name: str = "Base"
    description: str = "Base translation backend"
    
    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate text from source to target language"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this backend is available (dependencies installed)"""
        pass
    
    @abstractmethod
    def get_supported_pairs(self) -> List[tuple]:
        """Return list of supported (source, target) language pairs"""
        pass


# ============================================================
# Argos Translate Backend
# ============================================================

class ArgosBackend(TranslationBackend):
    """Argos Translate - fully offline, lightweight"""
    
    name = "Argos"
    description = "Offline • Fast • Lightweight"
    
    def __init__(self):
        self._argos_translate = None
        self._argos_package = None
        self._installed_langs = None
        
        try:
            from argostranslate import translate as argos_translate  # type: ignore
            from argostranslate import package as argos_package  # type: ignore
            self._argos_translate = argos_translate
            self._argos_package = argos_package
            self._installed_langs = argos_translate.get_installed_languages()
        except Exception:
            pass
    
    def is_available(self) -> bool:
        return self._argos_translate is not None and len(self._installed_langs or []) > 0
    
    def get_supported_pairs(self) -> List[tuple]:
        pairs = []
        if self._installed_langs:
            for src_lang in self._installed_langs:
                for dst_lang in self._installed_langs:
                    if src_lang.code != dst_lang.code:
                        try:
                            if src_lang.get_translation(dst_lang):
                                pairs.append((src_lang.code, dst_lang.code))
                        except Exception:
                            pass
        return pairs
    
    def _get_translation(self, src: str, dst: str):
        """Get Argos translation object for language pair"""
        if not self._installed_langs:
            return None
        src_lang = next((l for l in self._installed_langs if l.code == src), None)
        dst_lang = next((l for l in self._installed_langs if l.code == dst), None)
        if not src_lang or not dst_lang:
            return None
        try:
            return src_lang.get_translation(dst_lang)
        except Exception:
            return None
    
    def _find_croatian_fallback(self, for_source: bool = True) -> Optional[tuple]:
        """Find a fallback language for Croatian (sr, bs, sl)
        Returns (fallback_code, is_exact_match) or None
        """
        if not self._installed_langs:
            return None
        
        # Check if Croatian is directly available
        hr_lang = next((l for l in self._installed_langs if l.code == 'hr'), None)
        if hr_lang:
            return ('hr', True)
        
        # Try fallbacks in order
        for fallback in CROATIAN_FALLBACKS:
            fb_lang = next((l for l in self._installed_langs if l.code == fallback), None)
            if fb_lang:
                return (fallback, False)
        
        return None
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not text.strip():
            return ''
        
        if source_lang == target_lang:
            return text
        
        actual_src = source_lang
        actual_dst = target_lang
        used_fallback = False
        fallback_note = ""
        
        # Handle Croatian with fallbacks
        if source_lang == 'hr':
            fb = self._find_croatian_fallback(for_source=True)
            if fb:
                actual_src, is_exact = fb
                if not is_exact:
                    used_fallback = True
                    fallback_note = f"[Note: Using {actual_src.upper()} model for Croatian]\n"
        
        if target_lang == 'hr':
            fb = self._find_croatian_fallback(for_source=False)
            if fb:
                actual_dst, is_exact = fb
                if not is_exact:
                    used_fallback = True
                    if fallback_note:
                        fallback_note = f"[Note: Using {actual_src.upper()}→{actual_dst.upper()} for Croatian]\n"
                    else:
                        fallback_note = f"[Note: Using {actual_dst.upper()} model for Croatian]\n"
        
        # Try direct translation
        translator = self._get_translation(actual_src, actual_dst)
        if translator:
            try:
                result = translator.translate(text)
                return fallback_note + result if used_fallback else result
            except Exception as e:
                return f"[Argos error: {e}]\n{text}"
        
        # Try English pivot
        if actual_src != 'en' and actual_dst != 'en':
            t1 = self._get_translation(actual_src, 'en')
            t2 = self._get_translation('en', actual_dst)
            if t1 and t2:
                try:
                    mid = t1.translate(text)
                    result = t2.translate(mid)
                    return fallback_note + result if used_fallback else result
                except Exception as e:
                    return f"[Argos pivot error: {e}]\n{text}"
        
        return f"[Argos: No model for {source_lang}→{target_lang}]\n{text}"


# ============================================================
# MarianMT Backend (Hugging Face Transformers)
# ============================================================

class MarianMTBackend(TranslationBackend):
    """MarianMT via Hugging Face Transformers - higher quality, requires download"""
    
    name = "MarianMT"
    description = "High Quality • Neural • Larger Models"
    
    # Model mappings for language pairs
    # Note: For Croatian, we use 'sh' (Serbo-Croatian) or 'sla' (Slavic) models as fallback
    MODEL_MAP = {
        ('en', 'de'): 'Helsinki-NLP/opus-mt-en-de',
        ('de', 'en'): 'Helsinki-NLP/opus-mt-de-en',
        ('en', 'it'): 'Helsinki-NLP/opus-mt-en-it',
        ('it', 'en'): 'Helsinki-NLP/opus-mt-it-en',
        ('de', 'it'): 'Helsinki-NLP/opus-mt-de-it',
        ('it', 'de'): 'Helsinki-NLP/opus-mt-it-de',
        # Croatian/Serbo-Croatian models (using 'sh' = Serbo-Croatian ISO code)
        ('en', 'hr'): 'Helsinki-NLP/opus-mt-en-sh',   # English to Serbo-Croatian
        ('hr', 'en'): 'Helsinki-NLP/opus-mt-sh-en',   # Serbo-Croatian to English
    }
    
    # Models that are actually fallbacks (not exact Croatian)
    FALLBACK_MODELS = {
        ('en', 'hr'): 'Serbo-Croatian (sh)',
        ('hr', 'en'): 'Serbo-Croatian (sh)',
    }
    
    def __init__(self):
        self._transformers = None
        self._torch = None
        self._models: Dict[tuple, tuple] = {}  # (src, dst) -> (model, tokenizer)
        self._cache_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'marian')
        
        try:
            import transformers  # type: ignore
            self._transformers = transformers
            # Check for torch
            import torch  # type: ignore
            self._torch = torch
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        return self._transformers is not None and self._torch is not None
    
    def get_supported_pairs(self) -> List[tuple]:
        if not self.is_available():
            return []
        return list(self.MODEL_MAP.keys())
    
    def _load_model(self, source_lang: str, target_lang: str):
        """Load or get cached model and tokenizer"""
        pair = (source_lang, target_lang)
        
        if pair in self._models:
            return self._models[pair]
        
        model_name = self.MODEL_MAP.get(pair)
        if not model_name:
            return None, None
        
        try:
            from transformers import MarianMTModel, MarianTokenizer  # type: ignore
            
            # Create cache directory
            os.makedirs(self._cache_dir, exist_ok=True)
            
            tokenizer = MarianTokenizer.from_pretrained(
                model_name,
                cache_dir=self._cache_dir
            )
            model = MarianMTModel.from_pretrained(
                model_name,
                cache_dir=self._cache_dir
            )
            
            self._models[pair] = (model, tokenizer)
            return model, tokenizer
            
        except Exception as e:
            print(f"MarianMT load error: {e}")
            return None, None
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not text.strip():
            return ''
        
        if source_lang == target_lang:
            return text
        
        if not self.is_available():
            return f"[MarianMT not available - install transformers & torch]\n{text}"
        
        # Check if this is a fallback model
        pair = (source_lang, target_lang)
        fallback_note = ""
        if pair in self.FALLBACK_MODELS:
            fallback_note = f"[Note: Using {self.FALLBACK_MODELS[pair]} model for Croatian]\n"
        
        model, tokenizer = self._load_model(source_lang, target_lang)
        
        if model is None:
            # Try English pivot
            if source_lang != 'en' and target_lang != 'en':
                model1, tok1 = self._load_model(source_lang, 'en')
                model2, tok2 = self._load_model('en', target_lang)
                if model1 and model2:
                    try:
                        # First translation
                        inputs1 = tok1(text, return_tensors="pt", padding=True, truncation=True)
                        outputs1 = model1.generate(**inputs1)
                        mid_text = tok1.decode(outputs1[0], skip_special_tokens=True)
                        
                        # Second translation
                        inputs2 = tok2(mid_text, return_tensors="pt", padding=True, truncation=True)
                        outputs2 = model2.generate(**inputs2)
                        result = tok2.decode(outputs2[0], skip_special_tokens=True)
                        return fallback_note + result if fallback_note else result
                    except Exception as e:
                        return f"[MarianMT pivot error: {e}]\n{text}"
            
            return f"[MarianMT: No model for {source_lang}→{target_lang}]\n{text}"
        
        try:
            inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True)
            outputs = model.generate(**inputs)
            result = tokenizer.decode(outputs[0], skip_special_tokens=True)
            return fallback_note + result if fallback_note else result
        except Exception as e:
            return f"[MarianMT error: {e}]\n{text}"


# ============================================================
# M2M100 Backend (Facebook's multilingual model)
# ============================================================

class M2M100Backend(TranslationBackend):
    """M2M100 - Facebook's many-to-many multilingual model"""
    
    name = "M2M-100"
    description = "Multilingual • Any-to-Any • Large"
    
    # M2M100 language codes
    LANG_CODES = {
        'en': 'en',
        'de': 'de', 
        'it': 'it',
        'hr': 'hr',  # Croatian is supported directly!
    }
    
    def __init__(self):
        self._transformers = None
        self._model = None
        self._tokenizer = None
        self._cache_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'm2m100')
        
        try:
            import transformers  # type: ignore
            import torch  # type: ignore
            self._transformers = transformers
            self._torch = torch
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        return self._transformers is not None
    
    def get_supported_pairs(self) -> List[tuple]:
        if not self.is_available():
            return []
        # M2M100 supports all combinations
        langs = list(self.LANG_CODES.keys())
        return [(s, t) for s in langs for t in langs if s != t]
    
    def _load_model(self):
        """Load or get cached model"""
        if self._model is not None:
            return self._model, self._tokenizer
        
        try:
            from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer  # type: ignore
            
            os.makedirs(self._cache_dir, exist_ok=True)
            
            # Use the smaller 418M model for better performance
            model_name = "facebook/m2m100_418M"
            
            self._tokenizer = M2M100Tokenizer.from_pretrained(
                model_name,
                cache_dir=self._cache_dir
            )
            self._model = M2M100ForConditionalGeneration.from_pretrained(
                model_name,
                cache_dir=self._cache_dir
            )
            
            return self._model, self._tokenizer
        except Exception as e:
            print(f"M2M100 load error: {e}")
            return None, None
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not text.strip():
            return ''
        
        if source_lang == target_lang:
            return text
        
        if not self.is_available():
            return f"[M2M100 not available - install transformers & torch]\n{text}"
        
        model, tokenizer = self._load_model()
        if model is None:
            return f"[M2M100: Failed to load model]\n{text}"
        
        try:
            tokenizer.src_lang = self.LANG_CODES.get(source_lang, source_lang)
            encoded = tokenizer(text, return_tensors="pt", padding=True, truncation=True)
            
            generated = model.generate(
                **encoded,
                forced_bos_token_id=tokenizer.get_lang_id(self.LANG_CODES.get(target_lang, target_lang))
            )
            
            return tokenizer.decode(generated[0], skip_special_tokens=True)
        except Exception as e:
            return f"[M2M100 error: {e}]\n{text}"


# ============================================================
# Main Translator Class (Backend Manager)
# ============================================================

class Translator:
    """Multi-backend translator with backend switching support"""
    
    # Available backends in order of preference
    BACKENDS = {
        'argos': ArgosBackend,
        'marian': MarianMTBackend,
        'm2m100': M2M100Backend,
    }
    
    BACKEND_DISPLAY_NAMES = {
        'argos': '🚀 Argos (Fast/Offline)',
        'marian': '🧠 MarianMT (Quality)',
        'm2m100': '🌐 M2M-100 (Multilingual)',
    }
    
    def __init__(self, backend: str = 'argos'):
        self._backends: Dict[str, TranslationBackend] = {}
        self._current_backend_name = backend
        
        # Initialize all backends (lazy loading for heavy ones)
        for name, cls in self.BACKENDS.items():
            try:
                self._backends[name] = cls()
            except Exception:
                pass
    
    @property
    def current_backend(self) -> Optional[TranslationBackend]:
        return self._backends.get(self._current_backend_name)
    
    @property
    def current_backend_name(self) -> str:
        return self._current_backend_name
    
    def set_backend(self, backend_name: str) -> bool:
        """Switch to a different translation backend"""
        if backend_name in self._backends:
            if self._backends[backend_name].is_available():
                self._current_backend_name = backend_name
                return True
        return False
    
    def get_available_backends(self) -> Dict[str, str]:
        """Return dict of available backend names and display names"""
        available = {}
        for name, backend in self._backends.items():
            try:
                if backend.is_available():
                    available[name] = self.BACKEND_DISPLAY_NAMES.get(name, name)
            except Exception:
                pass
        return available
    
    def get_all_backends(self) -> Dict[str, tuple]:
        """Return all backends with their availability status"""
        result = {}
        for name, backend in self._backends.items():
            try:
                available = backend.is_available()
                display = self.BACKEND_DISPLAY_NAMES.get(name, name)
                result[name] = (display, available)
            except Exception:
                result[name] = (self.BACKEND_DISPLAY_NAMES.get(name, name), False)
        return result
    
    def get_supported_languages(self) -> Dict[str, str]:
        return LANG_NAMES.copy()
    
    def detect_language(self, text: str) -> Optional[str]:
        return detect_language(text)
    
    def translate(self, text: str, source_lang: Optional[str], target_lang: str, autodetect: bool = False) -> str:
        """Translate text using the current backend"""
        content = (text or '').strip()
        if not content:
            return ''
        
        # Handle autodetect
        src = source_lang
        if autodetect or not src or src == 'auto':
            detected = detect_language(content)
            src = detected or 'en'
        
        if src == target_lang:
            return content
        
        backend = self.current_backend
        if not backend or not backend.is_available():
            # Try fallback to argos
            backend = self._backends.get('argos')
            if not backend or not backend.is_available():
                return f"[No translation backend available]\n{content}"
        
        return backend.translate(content, src, target_lang)
