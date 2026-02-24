"""
SikuliX wrapper — image-based recognition.
Uses either sikulix4python (if installed) or SikuliX JAR runner (configurable path).
Mandatory in backend: configure sikulix_jar_path in backend config or settings.
"""
from pathlib import Path
from typing import Optional

# Option 1: sikulix4python (pip)
_sikulix4python = None
try:
    from sikulix4python.sikulix import Sikulix
    _sikulix4python = Sikulix
except ImportError:
    pass

# Option 2: JAR runner (used when sikulix4python not available)
from automation_os.tools.sikulix_jar_runner import find_with_jar as _find_with_jar


class SikuliXWrapper:
    """SikuliX backend: sikulix4python or JAR runner."""

    def __init__(self, jar_path: Optional[str] = None):
        self._sikuli = None
        self._jar_path = jar_path
        if _sikulix4python:
            try:
                self._sikuli = _sikulix4python()
            except Exception:
                pass
        if self._sikuli is None and jar_path and Path(jar_path).exists():
            self._jar_path = jar_path
        elif self._sikuli is None:
            if jar_path and Path(jar_path).exists():
                self._jar_path = jar_path
            else:
                raise RuntimeError(
                    "SikuliX not available. Set sikulix_jar_path in backend config (e.g. C:\\Users\\parav\\Downloads\\sikulixide-2.0.5.jar) or install sikulix4python."
                )

    def find(self, template_path: str, similarity: float = 0.8) -> Optional[dict]:
        """Find template on screen. Returns coords and confidence or None."""
        path = Path(template_path)
        if not path.exists():
            return None
        if self._sikuli is not None:
            try:
                match = self._sikuli.find(str(path), similarity=similarity)
                if match:
                    return {
                        "coords": (match.x + match.w // 2, match.y + match.h // 2),
                        "confidence": similarity,
                        "bbox": (match.x, match.y, match.w, match.h),
                    }
            except Exception:
                pass
            return None
        if self._jar_path:
            return _find_with_jar(self._jar_path, str(path), similarity=similarity)
        return None

    def click(self, x: int, y: int) -> None:
        """Click at coordinates (only when using sikulix4python)."""
        if self._sikuli is not None:
            self._sikuli.click(x, y)
        else:
            import pyautogui
            pyautogui.click(x, y)
