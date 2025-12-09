"""
Main application window - Modern UI
"""
import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import threading
import os
import sys
import time
from typing import cast, Tuple, Optional
import queue
from PIL import Image, ImageTk  # type: ignore
import subprocess

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.core import ScreenshotSelector, capture_screen_region, OCRProcessor, Translator, Rephraser


class ModernStyle:
    """Modern grey color scheme and styling constants"""
    # Colors - Modern Grey Theme
    BG_PRIMARY = "#1e1e1e"      # Dark grey background
    BG_SECONDARY = "#2d2d2d"    # Slightly lighter grey
    BG_CARD = "#363636"         # Card background
    BG_INPUT = "#252525"        # Input field background
    
    ACCENT_PRIMARY = "#007acc"   # Blue accent (like VS Code)
    ACCENT_SECONDARY = "#3d3d3d" # Subtle accent
    ACCENT_SUCCESS = "#4ec9b0"   # Teal/cyan success
    ACCENT_WARNING = "#dcdcaa"   # Warm yellow
    ACCENT_DANGER = "#f14c4c"    # Red for destructive actions
    
    TEXT_PRIMARY = "#e0e0e0"     # Light grey text
    TEXT_SECONDARY = "#9d9d9d"   # Medium grey text
    TEXT_MUTED = "#6e6e6e"       # Muted grey text
    
    # Fonts
    FONT_HEADER = ("Segoe UI", 22, "bold")
    FONT_TITLE = ("Segoe UI", 13, "bold")
    FONT_BODY = ("Segoe UI", 11)
    FONT_SMALL = ("Segoe UI", 9)
    FONT_MONO = ("Consolas", 11)
    
    # Dimensions
    PADDING = 15
    BORDER_RADIUS = 8
    BTN_PADDING_X = 18
    BTN_PADDING_Y = 8


class MainWindow:
    """Main application window with modern UI"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Screen Translator")
        self.root.geometry("1100x750")
        self.root.resizable(True, True)
        self.root.configure(bg=ModernStyle.BG_PRIMARY)
        
        # Initialize core components
        # OCR languages: eng=English, deu=German, ita=Italian, hrv=Croatian
        self.ocr_processor = OCRProcessor(['eng', 'deu', 'ita', 'hrv'])
        self.translator = Translator()
        self.rephraser = Rephraser()
        self.screenshot_selector = None
        self.ui_queue: queue.Queue = queue.Queue()
        self._preview_img_ref = None
        
        # Live translation state
        self._live_translate_timer: Optional[str] = None
        self._live_translate_delay = 500  # milliseconds
        self._last_input_text = ""
        
        # Configure ttk styles
        self._configure_styles()
        
        # Create UI
        self.create_widgets()
        
        # Set minimum window size
        self.root.minsize(900, 600)
        
        # Start UI queue processor
        self.root.after(50, self._process_ui_queue)
    
    def _configure_styles(self):
        """Configure ttk styles for modern look"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure dropdown/combobox
        style.configure(
            "Modern.TCombobox",
            fieldbackground=ModernStyle.BG_INPUT,
            background=ModernStyle.BG_CARD,
            foreground=ModernStyle.TEXT_PRIMARY,
            arrowcolor=ModernStyle.TEXT_PRIMARY,
            padding=8
        )
        
        # Configure checkbutton
        style.configure(
            "Modern.TCheckbutton",
            background=ModernStyle.BG_SECONDARY,
            foreground=ModernStyle.TEXT_PRIMARY,
            font=ModernStyle.FONT_BODY
        )
    
    def create_widgets(self):
        """Create all UI components with modern design"""
        
        # ===== Main Container =====
        main_container = tk.Frame(self.root, bg=ModernStyle.BG_PRIMARY)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        
        # ===== Header Section =====
        self._create_header(main_container)
        
        # ===== Top Controls Row =====
        self._create_controls(main_container)
        
        # ===== Main Content Area (Side by Side) =====
        content_frame = tk.Frame(main_container, bg=ModernStyle.BG_PRIMARY)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(15, 0))
        
        # Configure grid weights for responsive layout
        content_frame.columnconfigure(0, weight=1)
        content_frame.columnconfigure(1, weight=1)
        content_frame.rowconfigure(0, weight=1)
        
        # Left Panel - Input
        self._create_input_panel(content_frame)
        
        # Right Panel - Output
        self._create_output_panel(content_frame)
        
        # ===== Status Bar =====
        self._create_status_bar()
    
    def _create_header(self, parent):
        """Create header section"""
        header_frame = tk.Frame(parent, bg=ModernStyle.BG_PRIMARY)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # App title
        title_label = tk.Label(
            header_frame,
            text="🌐 Screen Translator",
            font=ModernStyle.FONT_HEADER,
            bg=ModernStyle.BG_PRIMARY,
            fg=ModernStyle.TEXT_PRIMARY
        )
        title_label.pack(side=tk.LEFT)
        
        # Subtitle
        subtitle = tk.Label(
            header_frame,
            text="Capture • OCR • Translate",
            font=ModernStyle.FONT_SMALL,
            bg=ModernStyle.BG_PRIMARY,
            fg=ModernStyle.TEXT_SECONDARY
        )
        subtitle.pack(side=tk.LEFT, padx=(15, 0), pady=(12, 0))
    
    def _create_controls(self, parent):
        """Create control panel with buttons and options"""
        controls_frame = tk.Frame(parent, bg=ModernStyle.BG_SECONDARY, pady=12, padx=15)
        controls_frame.pack(fill=tk.X)
        
        # Left side - Capture controls
        left_controls = tk.Frame(controls_frame, bg=ModernStyle.BG_SECONDARY)
        left_controls.pack(side=tk.LEFT)
        
        # Capture button (prominent)
        self.capture_btn = self._create_button(
            left_controls,
            text="📸 Capture Screen",
            command=self.capture_screen,
            bg=ModernStyle.ACCENT_PRIMARY,
            fg=ModernStyle.TEXT_PRIMARY,
            font=("Segoe UI", 11, "bold")
        )
        self.capture_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Open folder button
        folder_btn = self._create_button(
            left_controls,
            text="📂 Screenshots",
            command=self.open_screenshots_folder,
            bg=ModernStyle.ACCENT_SECONDARY,
            fg=ModernStyle.TEXT_PRIMARY
        )
        folder_btn.pack(side=tk.LEFT, padx=(0, 20))
        
        # Separator
        sep = tk.Frame(left_controls, bg=ModernStyle.TEXT_MUTED, width=1, height=30)
        sep.pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # Auto-translate checkbox (for OCR)
        self.auto_translate_var = tk.BooleanVar(value=True)
        auto_check = tk.Checkbutton(
            left_controls,
            text="Auto-translate OCR",
            variable=self.auto_translate_var,
            bg=ModernStyle.BG_SECONDARY,
            fg=ModernStyle.TEXT_PRIMARY,
            selectcolor=ModernStyle.BG_INPUT,
            activebackground=ModernStyle.BG_SECONDARY,
            activeforeground=ModernStyle.TEXT_PRIMARY,
            font=ModernStyle.FONT_BODY
        )
        auto_check.pack(side=tk.LEFT, padx=(10, 5))
        
        # Live translate checkbox (translate while typing)
        self.live_translate_var = tk.BooleanVar(value=True)
        live_check = tk.Checkbutton(
            left_controls,
            text="⚡ Live",
            variable=self.live_translate_var,
            bg=ModernStyle.BG_SECONDARY,
            fg=ModernStyle.ACCENT_SUCCESS,
            selectcolor=ModernStyle.BG_INPUT,
            activebackground=ModernStyle.BG_SECONDARY,
            activeforeground=ModernStyle.ACCENT_SUCCESS,
            font=("Segoe UI", 10, "bold")
        )
        live_check.pack(side=tk.LEFT, padx=5)
        
        # Separator before backend selector
        sep2 = tk.Frame(left_controls, bg=ModernStyle.TEXT_MUTED, width=1, height=30)
        sep2.pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # Backend selector
        tk.Label(
            left_controls,
            text="Engine:",
            font=ModernStyle.FONT_SMALL,
            bg=ModernStyle.BG_SECONDARY,
            fg=ModernStyle.TEXT_SECONDARY
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self._update_backend_options()
        # Set initial value to the display name of current backend
        initial_backend = self.translator.current_backend_name
        initial_display = self._backend_reverse_map.get(initial_backend, list(self._backend_display_map.keys())[0] if self._backend_display_map else '')
        self.backend_var = tk.StringVar(value=initial_display)
        
        self.backend_menu = ttk.Combobox(
            left_controls,
            textvariable=self.backend_var,
            values=list(self._backend_display_map.keys()),
            width=22,
            state='readonly'
        )
        self.backend_menu.pack(side=tk.LEFT)
        self.backend_menu.bind('<<ComboboxSelected>>', self._on_backend_change)
        
        # Right side - Preview (small thumbnail)
        right_controls = tk.Frame(controls_frame, bg=ModernStyle.BG_SECONDARY)
        right_controls.pack(side=tk.RIGHT)
        
        preview_container = tk.Frame(right_controls, bg=ModernStyle.BG_CARD, padx=3, pady=3)
        preview_container.pack(side=tk.RIGHT)
        
        self.preview_label = tk.Label(
            preview_container,
            text="No capture",
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_MUTED,
            width=15,
            height=3,
            font=ModernStyle.FONT_SMALL
        )
        self.preview_label.pack()
    
    def _create_input_panel(self, parent):
        """Create left input panel"""
        # Card container
        input_card = tk.Frame(parent, bg=ModernStyle.BG_CARD, padx=15, pady=15)
        input_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        
        # Header row
        header_row = tk.Frame(input_card, bg=ModernStyle.BG_CARD)
        header_row.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(
            header_row,
            text="📝 Input",
            font=ModernStyle.FONT_TITLE,
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_PRIMARY
        ).pack(side=tk.LEFT)
        
        # Language selector
        lang_frame = tk.Frame(header_row, bg=ModernStyle.BG_CARD)
        lang_frame.pack(side=tk.RIGHT)
        
        tk.Label(
            lang_frame,
            text="From:",
            font=ModernStyle.FONT_BODY,
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_SECONDARY
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self.src_lang_var = tk.StringVar(value='auto')
        self.src_lang_menu = ttk.Combobox(
            lang_frame,
            textvariable=self.src_lang_var,
            values=['auto', 'en', 'de', 'it', 'hr'],
            width=8,
            state='readonly'
        )
        self.src_lang_menu.pack(side=tk.LEFT)
        
        # Input text area
        self.input_text = tk.Text(
            input_card,
            wrap=tk.WORD,
            font=ModernStyle.FONT_MONO,
            bg=ModernStyle.BG_INPUT,
            fg=ModernStyle.TEXT_PRIMARY,
            insertbackground=ModernStyle.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=12,
            pady=12,
            highlightthickness=1,
            highlightbackground=ModernStyle.BG_SECONDARY,
            highlightcolor=ModernStyle.ACCENT_PRIMARY
        )
        self.input_text.pack(fill=tk.BOTH, expand=True)
        
        # Add scrollbar
        input_scroll = tk.Scrollbar(self.input_text, command=self.input_text.yview)
        input_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.input_text.configure(yscrollcommand=input_scroll.set)
        
        # Bind text changes for live translation
        self.input_text.bind('<KeyRelease>', self._on_input_change)
        self.input_text.bind('<<Paste>>', lambda e: self.root.after(10, self._on_input_change))
        
        # Bottom buttons row
        btn_row = tk.Frame(input_card, bg=ModernStyle.BG_CARD)
        btn_row.pack(fill=tk.X, pady=(10, 0))
        
        clear_btn = self._create_button(
            btn_row,
            text="🗑️ Clear",
            command=lambda: self.input_text.delete(1.0, tk.END),
            bg=ModernStyle.ACCENT_DANGER,
            small=True
        )
        clear_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        copy_btn = self._create_button(
            btn_row,
            text="📋 Copy",
            command=self.copy_input_text,
            bg=ModernStyle.ACCENT_SECONDARY,
            small=True
        )
        copy_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        paste_btn = self._create_button(
            btn_row,
            text="📥 Paste",
            command=self._paste_to_input,
            bg=ModernStyle.ACCENT_SECONDARY,
            small=True
        )
        paste_btn.pack(side=tk.LEFT)
        
        # Translate button (prominent)
        self.translate_btn = self._create_button(
            btn_row,
            text="🌍 Translate →",
            command=self.translate_manual,
            bg=ModernStyle.ACCENT_SUCCESS,
            fg=ModernStyle.BG_PRIMARY,
            font=("Segoe UI", 11, "bold")
        )
        self.translate_btn.pack(side=tk.RIGHT)
    
    def _create_output_panel(self, parent):
        """Create right output panel"""
        # Card container
        output_card = tk.Frame(parent, bg=ModernStyle.BG_CARD, padx=15, pady=15)
        output_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        
        # Header row
        header_row = tk.Frame(output_card, bg=ModernStyle.BG_CARD)
        header_row.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(
            header_row,
            text="🌍 Output",
            font=ModernStyle.FONT_TITLE,
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_PRIMARY
        ).pack(side=tk.LEFT)
        
        # Target language selector
        lang_frame = tk.Frame(header_row, bg=ModernStyle.BG_CARD)
        lang_frame.pack(side=tk.RIGHT)
        
        tk.Label(
            lang_frame,
            text="To:",
            font=ModernStyle.FONT_BODY,
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_SECONDARY
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self.dst_lang_var = tk.StringVar(value='de')
        self.dst_lang_menu = ttk.Combobox(
            lang_frame,
            textvariable=self.dst_lang_var,
            values=['en', 'de', 'it', 'hr'],
            width=8,
            state='readonly'
        )
        self.dst_lang_menu.pack(side=tk.LEFT)
        
        # Output text area
        self.translation_text = tk.Text(
            output_card,
            wrap=tk.WORD,
            font=ModernStyle.FONT_MONO,
            bg=ModernStyle.BG_INPUT,
            fg=ModernStyle.TEXT_PRIMARY,
            insertbackground=ModernStyle.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=12,
            pady=12,
            highlightthickness=1,
            highlightbackground=ModernStyle.BG_SECONDARY,
            highlightcolor=ModernStyle.ACCENT_PRIMARY
        )
        self.translation_text.pack(fill=tk.BOTH, expand=True)
        
        # Add scrollbar
        output_scroll = tk.Scrollbar(self.translation_text, command=self.translation_text.yview)
        output_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.translation_text.configure(yscrollcommand=output_scroll.set)
        
        # Bottom row - Rephrase controls
        btn_row = tk.Frame(output_card, bg=ModernStyle.BG_CARD)
        btn_row.pack(fill=tk.X, pady=(10, 0))
        
        # Tone selector
        tk.Label(
            btn_row,
            text="Tone:",
            font=ModernStyle.FONT_BODY,
            bg=ModernStyle.BG_CARD,
            fg=ModernStyle.TEXT_SECONDARY
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self.tone_var = tk.StringVar(value='Formal')
        self.tone_menu = ttk.Combobox(
            btn_row,
            textvariable=self.tone_var,
            values=['Formal', 'Neutral', 'Friendly', 'Concise', 'Elaborate'],
            width=10,
            state='readonly'
        )
        self.tone_menu.pack(side=tk.LEFT, padx=(0, 8))
        
        # Model selector (if multiple models available)
        model_names = self.rephraser.get_model_names()
        if model_names:
            tk.Label(
                btn_row,
                text="Model:",
                font=ModernStyle.FONT_BODY,
                bg=ModernStyle.BG_CARD,
                fg=ModernStyle.TEXT_SECONDARY
            ).pack(side=tk.LEFT, padx=(0, 5))
            
            self.rephrase_model_var = tk.StringVar(value=self.rephraser.current_model_name)
            self.rephrase_model_menu = ttk.Combobox(
                btn_row,
                textvariable=self.rephrase_model_var,
                values=model_names,
                width=18,
                state='readonly'
            )
            self.rephrase_model_menu.pack(side=tk.LEFT, padx=(0, 8))
            self.rephrase_model_menu.bind('<<ComboboxSelected>>', self._on_rephrase_model_change)
        else:
            self.rephrase_model_var = None
            self.rephrase_model_menu = None
        
        self.rephrase_btn = self._create_button(
            btn_row,
            text="✍️ Rephrase",
            command=self.rephrase_output,
            bg="#8e44ad",  # Purple for rephrase
            small=True
        )
        self.rephrase_btn.pack(side=tk.LEFT, padx=(0, 8))
        
        # Show status if no models available
        if not self.rephraser.is_available:
            status_label = tk.Label(
                btn_row,
                text="(No LLM model)",
                font=ModernStyle.FONT_SMALL,
                bg=ModernStyle.BG_CARD,
                fg="#e74c3c"  # Red warning
            )
            status_label.pack(side=tk.LEFT)
        
        # Copy output button
        copy_out_btn = self._create_button(
            btn_row,
            text="📋 Copy",
            command=self._copy_output_text,
            bg=ModernStyle.ACCENT_SECONDARY,
            small=True
        )
        copy_out_btn.pack(side=tk.RIGHT)
        
        clear_out_btn = self._create_button(
            btn_row,
            text="🗑️ Clear",
            command=lambda: self.translation_text.delete(1.0, tk.END),
            bg=ModernStyle.ACCENT_DANGER,
            small=True
        )
        clear_out_btn.pack(side=tk.RIGHT, padx=(0, 5))
    
    def _create_status_bar(self):
        """Create status bar at bottom"""
        self.status_label = tk.Label(
            self.root,
            text="Ready",
            font=ModernStyle.FONT_BODY,
            bg=ModernStyle.BG_SECONDARY,
            fg=ModernStyle.TEXT_SECONDARY,
            anchor=tk.W,
            padx=20,
            pady=8
        )
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _update_backend_options(self):
        """Update the backend dropdown options based on available backends"""
        all_backends = self.translator.get_all_backends()
        self._backend_display_map = {}  # display_name -> internal_name
        self._backend_reverse_map = {}  # internal_name -> display_name
        
        for name, (display, available) in all_backends.items():
            if available:
                status = "✓"
            else:
                status = "✗"
            full_display = f"{status} {display}"
            self._backend_display_map[full_display] = name
            self._backend_reverse_map[name] = full_display
    
    def _on_backend_change(self, event=None):
        """Handle backend selection change"""
        selected_display = self.backend_var.get()
        internal_name = self._backend_display_map.get(selected_display)
        
        if internal_name:
            success = self.translator.set_backend(internal_name)
            if success:
                backend = self.translator.current_backend
                self.update_status(f"🔄 Switched to {backend.name if backend else internal_name}")
            else:
                self.update_status(f"❌ Backend {internal_name} not available")
                # Revert to current backend display
                current = self.translator.current_backend_name
                if current in self._backend_reverse_map:
                    self.backend_var.set(self._backend_reverse_map[current])
    
    def _create_button(self, parent, text, command, bg, fg=None, font=None, small=False):
        """Create a styled button"""
        if fg is None:
            fg = ModernStyle.TEXT_PRIMARY
        if font is None:
            font = ModernStyle.FONT_SMALL if small else ModernStyle.FONT_BODY
        
        padx = 12 if small else ModernStyle.BTN_PADDING_X
        pady = 6 if small else ModernStyle.BTN_PADDING_Y
        
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            font=font,
            padx=padx,
            pady=pady,
            relief=tk.FLAT,
            cursor='hand2',
            activebackground=bg,
            activeforeground=fg,
            bd=0
        )
        
        # Hover effects
        def on_enter(e):
            btn.configure(bg=self._lighten_color(bg))
        
        def on_leave(e):
            btn.configure(bg=bg)
        
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        
        return btn
    
    def _lighten_color(self, hex_color, factor=1.2):
        """Lighten a hex color"""
        try:
            hex_color = hex_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            r = min(255, int(r * factor))
            g = min(255, int(g * factor))
            b = min(255, int(b * factor))
            return f'#{r:02x}{g:02x}{b:02x}'
        except:
            return hex_color
    
    def _paste_to_input(self):
        """Paste clipboard content to input"""
        try:
            text = self.root.clipboard_get()
            self.input_text.delete(1.0, tk.END)
            self.input_text.insert(1.0, text)
        except tk.TclError:
            messagebox.showinfo("Clipboard", "Nothing to paste")
    
    def _copy_output_text(self):
        """Copy output text to clipboard"""
        text = self.translation_text.get(1.0, tk.END).strip()
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.update_status("📋 Output copied to clipboard!")
        else:
            messagebox.showinfo("No Text", "No text to copy")
    
    # ===== Core Functionality =====
    
    def _on_rephrase_model_change(self, event=None):
        """Handle rephrase model selection change."""
        if self.rephrase_model_var:
            model_name = self.rephrase_model_var.get()
            if self.rephraser.set_model_by_name(model_name):
                self.update_status(f"Rephrase model: {model_name}")
    
    def rephrase_output(self):
        """Use embedded rephraser to adjust tone of translated text."""
        text = self.translation_text.get(1.0, tk.END).strip()
        if not text:
            text = self.input_text.get(1.0, tk.END).strip()
        if not text:
            messagebox.showinfo("No Text", "Nothing to rephrase.")
            return

        lang = self.dst_lang_var.get()
        if lang not in ('en', 'de', 'it', 'hr'):
            try:
                detected = self.translator.detect_language(text)
                lang = detected or 'en'
            except Exception:
                lang = 'en'

        tone = self.tone_var.get()
        
        try:
            self.rephrase_btn.config(state=tk.DISABLED)
        except Exception:
            pass
        self.update_status("Rephrasing...")

        def work():
            try:
                result = self.rephraser.rephrase(text, lang=lang, tone=tone)
                def ui_done():
                    self.translation_text.delete(1.0, tk.END)
                    self.translation_text.insert(1.0, result)
                    self.update_status("✍️ Rephrasing complete")
                    try:
                        self.rephrase_btn.config(state=tk.NORMAL)
                    except Exception:
                        pass
                self.ui_queue.put(ui_done)
            except Exception as e:
                def ui_err():
                    messagebox.showerror("Rephrase Error", str(e))
                    self.update_status("❌ Rephrase error")
                    try:
                        self.rephrase_btn.config(state=tk.NORMAL)
                    except Exception:
                        pass
                self.ui_queue.put(ui_err)

        threading.Thread(target=work, daemon=True).start()
    
    def capture_screen(self):
        """Handle screen capture and OCR"""
        self.update_status("Select area to capture... (ESC or Right-click to cancel)")
        try:
            self.capture_btn.config(state=tk.DISABLED)
        except Exception:
            pass
        
        try:
            # Hide main window completely before capture
            self.root.withdraw()
            self.root.update_idletasks()
            self.root.update()
            # Give extra time for window manager to fully hide
            time.sleep(0.3)
            
            # Create selector and capture (selector has additional delay)
            selector = ScreenshotSelector()
            region = selector.select_region(delay=0.3)  # Additional delay inside selector
        finally:
            try:
                self.root.deiconify()
                self.root.lift()
                self.root.focus_force()
            except Exception:
                pass

        if not region and not getattr(selector, 'saved_capture_path', None):
            self.update_status("Capture cancelled")
            try:
                self.capture_btn.config(state=tk.NORMAL)
            except Exception:
                pass
            return

        if getattr(selector, 'saved_capture_path', None):
            screenshot_path_optional = selector.saved_capture_path
        else:
            screenshot_path_optional = os.path.join("screenshots", "capture.png")

        if not getattr(selector, 'saved_capture_path', None) and region is None:
            self.update_status("Capture cancelled")
            return

        screenshot_path = cast(str, screenshot_path_optional)
        region_tuple = cast(Tuple[int, int, int, int], region) if region is not None else None

        def worker():
            try:
                if not getattr(selector, 'saved_capture_path', None):
                    self.update_status("Capturing screenshot...")
                    assert region_tuple is not None
                    os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
                    capture_screen_region(region_tuple, screenshot_path)

                self.update_status("Performing OCR...")
                text = self.ocr_processor.extract_text(screenshot_path)

                def ui_update():
                    try:
                        self._update_preview(screenshot_path)
                    except Exception:
                        pass
                    self.input_text.delete(1.0, tk.END)
                    self.input_text.insert(1.0, text)
                    if text:
                        word_count = len(text.split())
                        self.update_status(f"✅ OCR complete! Found {word_count} words")
                    else:
                        self.update_status("⚠️ No text detected")
                    try:
                        self.capture_btn.config(state=tk.NORMAL)
                    except Exception:
                        pass
                    if text and self.auto_translate_var.get():
                        target = self.dst_lang_var.get()
                        self._translate_in_background(text, source_lang='auto', target_lang=target)
                self.ui_queue.put(ui_update)

            except Exception as e:
                def ui_err():
                    messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
                    self.update_status("❌ Error occurred")
                    try:
                        self.capture_btn.config(state=tk.NORMAL)
                    except Exception:
                        pass
                self.ui_queue.put(ui_err)

        threading.Thread(target=worker, daemon=True).start()
    
    def copy_input_text(self):
        """Copy input text to clipboard"""
        text = self.input_text.get(1.0, tk.END).strip()
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.update_status("📋 Text copied to clipboard!")
        else:
            messagebox.showinfo("No Text", "No text to copy")
    
    def _on_input_change(self, event=None):
        """Handle input text changes for live translation (debounced)"""
        # Only process if live translate is enabled
        if not self.live_translate_var.get():
            return
        
        # Get current text
        current_text = self.input_text.get(1.0, tk.END).strip()
        
        # Skip if text hasn't actually changed
        if current_text == self._last_input_text:
            return
        
        self._last_input_text = current_text
        
        # Cancel any pending translation
        if self._live_translate_timer:
            try:
                self.root.after_cancel(self._live_translate_timer)
            except Exception:
                pass
            self._live_translate_timer = None
        
        # Don't translate empty text
        if not current_text:
            self.translation_text.delete(1.0, tk.END)
            return
        
        # Schedule translation after delay (debounce)
        self._live_translate_timer = self.root.after(
            self._live_translate_delay,
            self._do_live_translate
        )
    
    def _do_live_translate(self):
        """Execute live translation (called after debounce delay)"""
        self._live_translate_timer = None
        
        text = self.input_text.get(1.0, tk.END).strip()
        if not text:
            return
        
        src = self.src_lang_var.get()
        dst = self.dst_lang_var.get()
        
        # Don't translate if same language
        if src != 'auto' and src == dst:
            self.translation_text.delete(1.0, tk.END)
            self.translation_text.insert(1.0, text)
            return
        
        self.update_status("⚡ Translating...")
        self._translate_in_background(text, source_lang=src, target_lang=dst)
    
    def _process_ui_queue(self):
        """Process queued UI updates on the main thread."""
        try:
            while True:
                fn = self.ui_queue.get_nowait()
                try:
                    fn()
                except Exception:
                    pass
        except queue.Empty:
            pass
        try:
            self.root.after(50, self._process_ui_queue)
        except Exception:
            pass

    def update_status(self, message):
        """Thread-safe status update"""
        def apply():
            self.status_label.config(text=message)
        self.ui_queue.put(apply)

    def _update_preview(self, image_path: str, max_width: int = 120):
        """Display thumbnail of last capture"""
        img = Image.open(image_path)
        w, h = img.size
        if w > max_width:
            ratio = max_width / float(w)
            img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(img)
        self.preview_label.config(image=tk_img, text="")
        self._preview_img_ref = tk_img

    def _translate_in_background(self, text: str, source_lang: str, target_lang: str):
        """Run translation on worker thread"""
        def work():
            try:
                autodetect = (source_lang == 'auto')
                src = None if autodetect else source_lang
                translated = self.translator.translate(text, src, target_lang, autodetect=autodetect)
                def ui_upd():
                    self.translation_text.delete(1.0, tk.END)
                    self.translation_text.insert(1.0, translated)
                    self.update_status("🌍 Translation complete")
                self.ui_queue.put(ui_upd)
            except Exception as e:
                def ui_err():
                    messagebox.showerror("Translation Error", str(e))
                    self.update_status("❌ Translation error")
                self.ui_queue.put(ui_err)
        threading.Thread(target=work, daemon=True).start()

    def translate_manual(self):
        """Translate text from the input area"""
        text = self.input_text.get(1.0, tk.END).strip()
        if not text:
            messagebox.showinfo("No Text", "Please enter text to translate.")
            return
        src = self.src_lang_var.get()
        dst = self.dst_lang_var.get()
        if src != 'auto' and src == dst:
            self.translation_text.delete(1.0, tk.END)
            self.translation_text.insert(1.0, text)
            self.update_status("Source and target are the same")
            return
        self.update_status("Translating...")
        self._translate_in_background(text, source_lang=src, target_lang=dst)

    def open_screenshots_folder(self):
        """Open the screenshots folder"""
        try:
            folder = os.path.abspath("screenshots")
            os.makedirs(folder, exist_ok=True)
            if sys.platform.startswith("linux"):
                subprocess.Popen(["xdg-open", folder])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            elif os.name == "nt":
                os.startfile(folder)  # type: ignore
            else:
                messagebox.showinfo("Screenshots", f"Folder: {folder}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder:\n{e}")


def main():
    """Main entry point"""
    root = tk.Tk()
    app = MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
