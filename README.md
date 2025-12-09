# 🌐 Screen Translator

A modern desktop application for capturing screen regions, performing OCR, and translating text between multiple languages — all offline and privacy-focused.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Linux-lightgrey.svg)

## ✨ Features

- 📸 **Screen Capture** — Select any area of your screen to capture text
- 🔍 **OCR** — Recognize text from screenshots using Tesseract
- 🌍 **Multi-Backend Translation** — Choose between:
  - **Argos Translate** — Fast, lightweight, offline
  - **MarianMT** — Helsinki-NLP transformer models
  - **M2M-100** — Facebook's multilingual model (100+ languages)
- ⚡ **Live Translation** — Translates as you type (with debouncing)
- ✍️ **LLM Rephrasing** — Adjust tone using local LLM models (TinyLlama, Phi-2, etc.)
- 🎨 **Modern UI** — Dark theme with side-by-side card layout
- 🔒 **Fully Offline** — No data sent to external servers

## 🗣️ Supported Languages

| Language | OCR | Translation | Rephrasing |
|----------|-----|-------------|------------|
| 🇬🇧 English | ✅ | ✅ | ✅ |
| 🇩🇪 German | ✅ | ✅ | ✅ |
| 🇮🇹 Italian | ✅ | ✅ | ✅ |
| 🇭🇷 Croatian | ✅ | ✅ | ✅ |

## 📦 Installation

### Prerequisites

- Python 3.8+
- Tesseract OCR
- `gnome-screenshot` (Linux)

### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu tesseract-ocr-ita tesseract-ocr-hrv gnome-screenshot
```

**Fedora:**
```bash
sudo dnf install tesseract tesseract-langpack-eng tesseract-langpack-deu tesseract-langpack-ita tesseract-langpack-hrv gnome-screenshot
```

### 2. Clone & Setup

```bash
git clone https://github.com/YOUR_USERNAME/translator.git
cd translator

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### 3. Run

```bash
source .venv/bin/activate
python main.py
```

## 🔧 Translation Backends

### Argos Translate (Default)
Lightweight and fast. Models are downloaded automatically on first use.

### MarianMT
Helsinki-NLP transformer models. Higher quality but requires more RAM (~2GB per model).

### M2M-100
Facebook's multilingual model. Best for less common language pairs. Requires ~2GB RAM.

Switch backends using the **Engine** dropdown in the toolbar.

## ✍️ LLM Rephrasing (Optional)

Rephrase translated text with different tones (Formal, Friendly, Concise, etc.) using local LLM models.

### Setup

1. Install llama-cpp-python:
```bash
pip install llama-cpp-python
```

2. Download a GGUF model to `models/rephraser/`:
```bash
mkdir -p models/rephraser
cd models/rephraser

# TinyLlama (recommended, ~638MB)
wget https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf
```

3. Restart the app — the model will appear in the **Model** dropdown.

### Supported Tones
- **Formal** — Professional business tone
- **Friendly** — Warm but professional
- **Concise** — Removes filler, gets to the point
- **Elaborate** — Adds detail and context
- **Neutral** — Balanced, standard tone

## 📁 Project Structure

```
translator/
├── src/
│   ├── core/
│   │   ├── screenshot.py   # Screen capture (gnome-screenshot)
│   │   ├── ocr.py          # Tesseract OCR
│   │   ├── translator.py   # Multi-backend translation
│   │   └── rephraser.py    # LLM-based rephrasing
│   └── ui/
│       └── main_window.py  # Tkinter GUI
├── models/
│   └── rephraser/          # GGUF models (user-provided)
├── screenshots/            # Captured images (gitignored)
├── assets/                 # App assets
├── main.py                 # Entry point
├── requirements.txt
└── LICENSE
```

## 🚀 Usage Tips

- **Live Translation**: Enabled by default. Type in the input box and translation happens automatically.
- **Screen Capture**: Click 📷 Capture, select a region, and OCR + translation runs automatically.
- **Swap Languages**: Click the ⇄ button to swap source and target languages.
- **Copy Output**: Click 📋 Copy to copy the translated text.

## 🛠️ Development

```bash
# Activate environment
source .venv/bin/activate

# Run with debug output
python main.py 2>&1 | tee debug.log
```

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

## 🙏 Acknowledgments

- [Argos Translate](https://github.com/argosopentech/argos-translate) — Offline translation
- [Hugging Face Transformers](https://huggingface.co/docs/transformers) — MarianMT & M2M-100
- [llama.cpp](https://github.com/ggerganov/llama.cpp) — Local LLM inference
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) — Text recognition
