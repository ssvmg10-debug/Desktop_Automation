"""
AirTest wrapper — optional; fuzzy template matching.
Use as fallback when OpenCV match fails. Install with: pip install airtest
"""
from pathlib import Path
from typing import Optional

_airtest_available = False
try:
    from airtest.core.cv import Template
    _airtest_available = True
except ImportError:
    pass


class AirTestWrapper:
    """Optional AirTest backend for fuzzy template matching."""

    def __init__(self, threshold: float = 0.8):
        if not _airtest_available:
            raise RuntimeError("AirTest not available. Install with: pip install airtest")
        self.threshold = threshold

    def find(self, template_path: str, screen_bgr=None) -> Optional[dict]:
        """
        Find template using AirTest. screen_bgr: optional BGR numpy array (converted to RGB for Airtest).
        Returns coords (center) and confidence or None.
        """
        path = Path(template_path)
        if not path.exists():
            return None
        try:
            t = Template(str(path), threshold=self.threshold)
            if screen_bgr is not None:
                import cv2
                screen_rgb = cv2.cvtColor(screen_bgr, cv2.COLOR_BGR2RGB)
                pos = t.match_in(screen_rgb)
            else:
                from airtest.core.api import G
                pos = t.match_in(G.DEVICE.snapshot())
            if pos:
                x, y = (pos[0], pos[1]) if hasattr(pos, "__getitem__") else (getattr(pos, "x", 0), getattr(pos, "y", 0))
                return {
                    "coords": (int(x), int(y)),
                    "confidence": self.threshold,
                    "bbox": None,
                }
        except Exception:
            pass
        return None
