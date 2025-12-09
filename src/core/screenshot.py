"""
Screenshot capture module - Simple and stable implementation
Uses scrot/gnome-screenshot for capture, avoids Tk overlay issues
"""
import os
import subprocess
import time
from PIL import Image
from typing import Optional, Tuple


class ScreenshotSelector:
    """Handle screenshot region selection using system tools (safer than Tk overlays)"""
    
    def __init__(self):
        self.saved_capture_path: Optional[str] = None
        
    def select_region(self, delay: float = 0.3) -> Optional[Tuple[int, int, int, int]]:
        """
        Use system screenshot tool for region selection.
        Falls back to full screen capture if no selection tool available.
        
        This approach is much safer than Tk overlays which can freeze the system.
        
        Returns:
            Tuple of (x, y, width, height) or None if cancelled
        """
        self.saved_capture_path = None
        
        # Wait for calling app to hide
        time.sleep(delay)
        
        # Generate output path
        ts = time.strftime('%Y%m%d_%H%M%S')
        os.makedirs('screenshots', exist_ok=True)
        output_path = os.path.join('screenshots', f'capture_{ts}.png')
        
        # Try different screenshot tools in order of preference
        success = False
        
        # Try gnome-screenshot (GNOME desktops)
        if not success and self._command_exists('gnome-screenshot'):
            try:
                result = subprocess.run(
                    ['gnome-screenshot', '-a', '-f', output_path],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        # Try scrot (common on many Linux systems)
        if not success and self._command_exists('scrot'):
            try:
                result = subprocess.run(
                    ['scrot', '-s', '-f', output_path],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        # Try maim (another Linux option)
        if not success and self._command_exists('maim'):
            try:
                result = subprocess.run(
                    ['maim', '-s', output_path],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        # Try spectacle (KDE)
        if not success and self._command_exists('spectacle'):
            try:
                result = subprocess.run(
                    ['spectacle', '-r', '-b', '-n', '-o', output_path],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        # Try flameshot (popular cross-platform tool)
        if not success and self._command_exists('flameshot'):
            try:
                result = subprocess.run(
                    ['flameshot', 'gui', '--raw'],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and result.stdout:
                    # flameshot outputs to stdout with --raw
                    with open(output_path, 'wb') as f:
                        f.write(result.stdout)
                    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                        success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        # Last resort: capture full screen with import (ImageMagick)
        if not success and self._command_exists('import'):
            try:
                result = subprocess.run(
                    ['import', output_path],
                    capture_output=True,
                    timeout=60
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    success = True
            except (subprocess.TimeoutExpired, Exception):
                pass
        
        if success and os.path.exists(output_path):
            self.saved_capture_path = output_path
            try:
                img = Image.open(output_path)
                w, h = img.size
                return (0, 0, w, h)
            except Exception:
                return (0, 0, 100, 100)
        
        return None
    
    def _command_exists(self, cmd: str) -> bool:
        """Check if a command exists on the system"""
        try:
            result = subprocess.run(
                ['which', cmd],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False


def capture_screen_region(region: Tuple[int, int, int, int], save_path: str = "capture.png") -> Image.Image:
    """
    Capture a specific region of the screen using pyautogui
    
    Args:
        region: Tuple of (x, y, width, height)
        save_path: Path to save the screenshot
        
    Returns:
        PIL Image object
    """
    import pyautogui
    time.sleep(0.2)
    screenshot = pyautogui.screenshot(region=region)
    screenshot.save(save_path)
    return screenshot
