#!/usr/bin/env python3
"""
Screen Translator - Main Entry Point
Capture screen regions, perform OCR, and translate text
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.ui import MainWindow
import tkinter as tk
import signal


def main():
    """Main application entry point"""
    root = tk.Tk()
    app = MainWindow(root)
    # Graceful Ctrl+C handling: quit the Tk loop on SIGINT
    try:
        signal.signal(signal.SIGINT, lambda s, f: root.quit())
    except Exception:
        pass
    try:
        root.mainloop()
    except KeyboardInterrupt:
        try:
            root.quit()
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
