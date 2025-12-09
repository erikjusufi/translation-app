"""
LLM-based business text rephrasing using llama-cpp-python.

Supports: English, German, Italian, Croatian
Tones: Formal, Neutral, Friendly, Concise, Elaborate
Models: Auto-discovers GGUF models in models/rephraser/
"""
from __future__ import annotations

import os
import re
from typing import Optional, List, Dict
from pathlib import Path


class Rephraser:
    """
    LLM-based text rephrasing using llama-cpp-python.
    Auto-discovers GGUF models from models/rephraser/ directory.
    """
    
    TONE_PROMPTS = {
        'Formal': "Rewrite the following text in a formal, professional business tone. Use complete sentences, avoid contractions, and be polite and respectful.",
        'Friendly': "Rewrite the following text in a warm, friendly but professional tone. Be approachable while maintaining professionalism.",
        'Concise': "Rewrite the following text to be more concise. Remove unnecessary words and filler phrases while keeping the core message clear.",
        'Elaborate': "Expand the following text with more detail and context. Add helpful explanations while maintaining professionalism.",
        'Neutral': "Rewrite the following text in a neutral, balanced professional tone.",
    }
    
    LANG_NAMES = {
        'en': 'English',
        'de': 'German', 
        'it': 'Italian',
        'hr': 'Croatian'
    }
    
    def __init__(self, model_dir: str = "./models/rephraser"):
        self._model_dir = Path(model_dir)
        self._llama_class = None
        self._loaded_model = None
        self._loaded_model_path: Optional[str] = None
        self._available_models: List[Dict] = []
        self._current_model_idx: int = 0
        
        # Check if llama-cpp-python is installed
        try:
            from llama_cpp import Llama
            self._llama_class = Llama
        except ImportError:
            self._llama_class = None
        
        # Discover available models
        self._discover_models()
    
    def _discover_models(self):
        """Find all GGUF models in the model directory"""
        self._available_models = []
        
        if not self._model_dir.exists():
            return
        
        for file in sorted(self._model_dir.iterdir()):
            if file.suffix.lower() == '.gguf' and file.is_file():
                # Extract friendly name from filename
                name = file.stem
                # Clean up common suffixes for display
                display_name = name
                for suffix in ['.Q4_K_M', '.Q4_K_S', '.Q5_K_M', '.Q8_0', '-GGUF']:
                    display_name = display_name.replace(suffix, '')
                display_name = display_name.replace('-', ' ').replace('_', ' ').title()
                
                self._available_models.append({
                    'path': str(file),
                    'filename': file.name,
                    'display_name': display_name,
                    'size_mb': file.stat().st_size / (1024 * 1024)
                })
    
    @property
    def is_available(self) -> bool:
        """Check if LLM rephrasing is available"""
        return self._llama_class is not None and len(self._available_models) > 0
    
    @property
    def available_models(self) -> List[Dict]:
        """Get list of available models with metadata"""
        return self._available_models.copy()
    
    @property
    def current_model(self) -> Optional[Dict]:
        """Get currently selected model info"""
        if not self._available_models:
            return None
        return self._available_models[self._current_model_idx]
    
    @property
    def current_model_name(self) -> str:
        """Get display name of current model"""
        model = self.current_model
        return model['display_name'] if model else "No Model"
    
    def get_model_names(self) -> List[str]:
        """Get list of model display names for UI"""
        return [m['display_name'] for m in self._available_models]
    
    def set_model_by_name(self, display_name: str) -> bool:
        """Switch to a model by its display name"""
        for i, model in enumerate(self._available_models):
            if model['display_name'] == display_name:
                if i != self._current_model_idx:
                    self._current_model_idx = i
                    # Unload current model so next rephrase loads the new one
                    self._loaded_model = None
                    self._loaded_model_path = None
                return True
        return False
    
    def _load_model(self) -> bool:
        """Load the current model (lazy loading)"""
        if not self._llama_class or not self._available_models:
            return False
        
        model_info = self.current_model
        if not model_info:
            return False
        
        model_path = model_info['path']
        
        # Already loaded?
        if self._loaded_model and self._loaded_model_path == model_path:
            return True
        
        # Unload previous model
        self._loaded_model = None
        self._loaded_model_path = None
        
        try:
            self._loaded_model = self._llama_class(
                model_path=model_path,
                n_ctx=2048,
                n_threads=4,
                n_gpu_layers=0,  # CPU only for compatibility
                verbose=False
            )
            self._loaded_model_path = model_path
            return True
        except Exception as e:
            print(f"Failed to load model: {e}")
            return False
    
    def rephrase(self, text: str, lang: str = 'en', tone: str = 'Neutral') -> str:
        """
        Rephrase text using the LLM.
        
        Args:
            text: Input text to rephrase
            lang: Language code ('en', 'de', 'it', 'hr')
            tone: Desired tone ('Formal', 'Neutral', 'Friendly', 'Concise', 'Elaborate')
            
        Returns:
            Rephrased text, or original text if LLM unavailable
            
        Raises:
            RuntimeError: If no LLM model is available
        """
        content = (text or "").strip()
        if not content:
            return ""
        
        if not self.is_available:
            raise RuntimeError(
                "No LLM model available for rephrasing.\n\n"
                "To enable rephrasing:\n"
                "1. Install: pip install llama-cpp-python\n"
                "2. Download a GGUF model to models/rephraser/\n"
                "   (e.g., TinyLlama, Phi-2, or Mistral)"
            )
        
        if not self._load_model():
            raise RuntimeError(f"Failed to load model: {self.current_model_name}")
        
        # Normalize inputs
        language = (lang or "en").strip().lower()
        lang_name = self.LANG_NAMES.get(language, 'English')
        
        tone_norm = (tone or "Neutral").strip().capitalize()
        if tone_norm not in self.TONE_PROMPTS:
            tone_norm = 'Neutral'
        
        tone_instruction = self.TONE_PROMPTS[tone_norm]
        
        # Build prompt (ChatML format for TinyLlama/similar)
        prompt = f"""<|system|>
You are a professional text editor. Your task is to rephrase business text.
{tone_instruction}
Keep the response in {lang_name}. Only output the rephrased text, nothing else.
</|system|>
<|user|>
{content}
</|user|>
<|assistant|>
"""
        
        try:
            response = self._loaded_model(
                prompt,
                max_tokens=512,
                temperature=0.3,
                stop=["</|assistant|>", "<|user|>", "\n\n\n"],
                echo=False
            )
            
            result = response['choices'][0]['text'].strip()
            
            # Clean up any remaining special tokens
            result = re.sub(r'<\|[^>]+\|>', '', result).strip()
            
            return result if result else content
            
        except Exception as e:
            raise RuntimeError(f"Rephrasing failed: {e}")
    
    def get_status(self) -> str:
        """Get a human-readable status string"""
        if not self._llama_class:
            return "❌ llama-cpp-python not installed"
        if not self._available_models:
            return "❌ No GGUF models found in models/rephraser/"
        return f"✅ {len(self._available_models)} model(s) available"
