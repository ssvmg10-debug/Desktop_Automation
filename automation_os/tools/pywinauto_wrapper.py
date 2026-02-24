"""
PyWinAuto wrapper — Windows UI Automation (control-based).
Use when the app exposes UIA tree (e.g. .NET / WPF). Optional fallback.
"""
import sys
from typing import Any, Optional

if sys.platform != "win32":
    raise ImportError("PyWinAuto is Windows-only")

try:
    from pywinauto import Application
    from pywinauto.findwindows import ElementNotFoundError
except ImportError:
    Application = None
    ElementNotFoundError = Exception  # type: ignore


class PyWinAutoWrapper:
    """Windows control-based automation. Optional; use after vision locates window."""

    def __init__(self):
        if Application is None:
            raise RuntimeError("pywinauto is required on Windows. Install with: pip install pywinauto")

    def connect_by_title(self, title: str, timeout: int = 5) -> Any:
        """Connect to a top-level window by title (partial match)."""
        app = Application(backend="uia").connect(title_re=f".*{title}.*", timeout=timeout)
        return app.top_window()

    def connect_by_process(self, process_id: int) -> Any:
        """Connect by process ID."""
        app = Application(backend="uia").connect(process=process_id)
        return app.top_window()

    def find_control(self, window: Any, control_type: str, title: Optional[str] = None) -> Optional[Any]:
        """Find child control by type and optional title."""
        try:
            if title:
                return window.child_window(title=title, control_type=control_type)
            return window.child_window(control_type=control_type)
        except ElementNotFoundError:
            return None

    def click_control(self, control: Any) -> None:
        """Click a control (Button, etc.)."""
        control.click_input()

    def set_edit_text(self, control: Any, text: str) -> None:
        """Set text of an Edit control."""
        control.set_focus()
        control.set_edit_text(text)
