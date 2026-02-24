"""
FlaUI wrapper — Windows UI Automation via FlaUI (UIA3).
Use for control-based fallback: find by name/automation id, get rect, return coords for click.
Install: pip install flaui-uiautomation-wrapper
"""
import sys
from typing import Optional

if sys.platform != "win32":
    raise ImportError("FlaUI is Windows-only")

_flaui_available = False
_flaui_module = None
try:
    import flaui
    _flaui_module = flaui
    _flaui_available = True
except ImportError:
    pass


class FlaUIWrapper:
    """Windows UI Automation via FlaUI. Find elements by name and return coords for click."""

    def __init__(self):
        if not _flaui_available or _flaui_module is None:
            raise RuntimeError(
                "FlaUI not available. Install with: pip install flaui-uiautomation-wrapper"
            )
        self._uia = getattr(_flaui_module, "UIA", None) or getattr(_flaui_module.uia, "UIA", None)
        if self._uia is None:
            raise RuntimeError("FlaUI UIA not found in flaui package")
        self._app = None

    def find_by_name(self, name: str, partial: bool = True) -> Optional[dict]:
        """
        Find first element with given name. Returns dict with coords (center) for compatibility with vision.
        """
        try:
            # Try common API patterns: FindElement, get_element_by_name, etc.
            finder = getattr(self._uia, "FindElement", None) or getattr(self._uia, "find_element", None)
            if finder is None and hasattr(self._uia, "get_desktop"):
                desktop = self._uia.get_desktop()
                el = getattr(desktop, "find_first", lambda **kw: None)(name=name)
            elif callable(finder):
                el = finder(name) if partial else finder(name)
            else:
                return None
            if el is None:
                return None
            rect = getattr(el, "BoundingRectangle", None) or getattr(el, "bounding_rectangle", None) or getattr(el, "Bounds", None)
            if rect is None:
                return None
            if hasattr(rect, "left"):
                l, r, t, b = rect.left, rect.right, rect.top, rect.bottom
            elif isinstance(rect, (list, tuple)) and len(rect) >= 4:
                l, t, w, h = rect[0], rect[1], rect[2], rect[3]
                r, b = l + w, t + h
            else:
                return None
            x = (l + r) // 2
            y = (t + b) // 2
            return {
                "coords": (int(x), int(y)),
                "confidence": 0.9,
                "bbox": (int(l), int(t), int(r - l), int(b - t)),
            }
        except Exception:
            return None

    def click_at(self, x: int, y: int) -> None:
        """Click at screen coordinates."""
        try:
            import pyautogui
            pyautogui.click(x, y)
        except Exception:
            pass
