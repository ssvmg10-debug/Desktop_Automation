"""
PyAutoGUI wrapper — universal mouse and keyboard automation.
Works on Windows, macOS, Linux.
"""
import time
from typing import Optional

try:
    import pyautogui
except ImportError:
    pyautogui = None


class PyAutoGUIWrapper:
    """Wrapper for PyAutoGUI actions."""

    def __init__(self, fail_safe: bool = True, pause: float = 0.1):
        if pyautogui is None:
            raise RuntimeError("pyautogui is required. Install with: pip install pyautogui")
        pyautogui.FAILSAFE = fail_safe
        pyautogui.PAUSE = pause

    def move_to(self, x: int, y: int, duration: Optional[float] = 0.1) -> None:
        pyautogui.moveTo(x, y, duration=duration or 0)

    def click(self, x: Optional[int] = None, y: Optional[int] = None, clicks: int = 1) -> None:
        if x is not None and y is not None:
            self.move_to(x, y)
        pyautogui.click(clicks=clicks)

    def double_click(self, x: Optional[int] = None, y: Optional[int] = None) -> None:
        if x is not None and y is not None:
            self.move_to(x, y)
        pyautogui.doubleClick()

    def type_text(self, text: str, interval: float = 0.05) -> None:
        pyautogui.write(text, interval=interval)

    def type_text_unicode(self, text: str, interval: float = 0.05) -> None:
        pyautogui.write(text, interval=interval)

    def hotkey(self, *keys: str) -> None:
        pyautogui.hotkey(*keys)

    def scroll(self, clicks: int, x: Optional[int] = None, y: Optional[int] = None) -> None:
        if x is not None and y is not None:
            self.move_to(x, y)
        pyautogui.scroll(clicks)

    def position(self) -> tuple:
        return pyautogui.position()
