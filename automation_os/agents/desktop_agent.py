"""
Desktop Agent — mouse and keyboard execution.
Uses PyAutoGUI (primary); optional PyWinAuto on Windows.
"""
import sys
from typing import Optional

from automation_os.tools.pyautogui_wrapper import PyAutoGUIWrapper

_pywinauto = None
if sys.platform == "win32":
    try:
        from automation_os.tools.pywinauto_wrapper import PyWinAutoWrapper
        _pywinauto = PyWinAutoWrapper()
    except Exception:
        pass


class DesktopAgent:
    """Execute clicks, typing, scroll. Vision provides coordinates; this performs actions."""

    def __init__(self):
        self._pyautogui = PyAutoGUIWrapper()

    def click(self, x: int, y: int, clicks: int = 1) -> None:
        self._pyautogui.click(x, y, clicks=clicks)

    def double_click(self, x: int, y: int) -> None:
        self._pyautogui.double_click(x, y)

    def type_text(self, text: str, interval: float = 0.05) -> None:
        self._pyautogui.type_text(text, interval=interval)

    def move_to(self, x: int, y: int, duration: Optional[float] = 0.1) -> None:
        self._pyautogui.move_to(x, y, duration=duration)

    def scroll(self, clicks: int, x: Optional[int] = None, y: Optional[int] = None) -> None:
        self._pyautogui.scroll(clicks, x=x, y=y)

    def hotkey(self, *keys: str) -> None:
        self._pyautogui.hotkey(*keys)

    @property
    def pywinauto(self):
        """Optional PyWinAuto for Windows control-based actions."""
        return _pywinauto
