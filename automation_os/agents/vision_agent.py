"""
Vision Agent — template matching with OpenCV (primary), Airtest, SikuliX (JAR or sikulix4python).
Orchestrates tools; Airtest and SikuliX are mandatory when configured.
"""
from pathlib import Path
from typing import Optional

from automation_os.tools.opencv_engine import OpenCVEngine
from automation_os.utils.screen_capture import capture_screen

def _init_airtest(threshold: float = 0.75):
    try:
        from automation_os.tools.airtest_wrapper import AirTestWrapper
        return AirTestWrapper(threshold=threshold)
    except Exception:
        return None


def _init_sikulix(jar_path: Optional[str] = None):
    try:
        from automation_os.tools.sikulix_wrapper import SikuliXWrapper
        return SikuliXWrapper(jar_path=jar_path)
    except Exception:
        return None


class VisionAgent:
    """Vision-first element detection: OpenCV → Airtest → SikuliX."""

    def __init__(
        self,
        default_threshold: float = 0.85,
        templates_dir: Optional[str] = None,
        use_airtest: bool = True,
        use_sikulix: bool = True,
        sikulix_jar_path: Optional[str] = None,
        airtest_threshold: float = 0.75,
    ):
        self.opencv = OpenCVEngine(default_threshold=default_threshold)
        self.templates_dir = Path(templates_dir) if templates_dir else None
        self._use_airtest = use_airtest
        self._use_sikulix = use_sikulix
        self._sikulix_jar_path = sikulix_jar_path
        self._airtest_threshold = airtest_threshold
        self._airtest = None
        self._sikuli = None
        if use_airtest:
            self._airtest = _init_airtest(airtest_threshold)
        if use_sikulix and (sikulix_jar_path or use_sikulix):
            self._sikuli = _init_sikulix(sikulix_jar_path)

    def _resolve_template(self, template: str) -> str:
        """Resolve template path (filename or path)."""
        p = Path(template)
        if p.is_absolute() and p.exists():
            return str(p)
        if self.templates_dir:
            alt = self.templates_dir / p.name
            if alt.exists():
                return str(alt)
        return template

    def find(
        self,
        template: str,
        screen_bgr=None,
        threshold: Optional[float] = None,
        multiscale: bool = True,
    ) -> Optional[dict]:
        """
        Find template on screen. OpenCV first, then Airtest, then SikuliX.
        """
        path = self._resolve_template(template)
        if not Path(path).exists():
            return None
        if screen_bgr is None:
            screen_bgr = capture_screen()

        # 1. OpenCV (primary, CPU)
        try:
            match = self.opencv.find(screen_bgr, path, threshold=threshold, multiscale=multiscale)
        except FileNotFoundError:
            match = None
        if match:
            return match

        # 2. Airtest (fuzzy) — mandatory when enabled
        if self._airtest:
            try:
                match = self._airtest.find(path, screen_bgr)
                if match:
                    return match
            except Exception:
                pass

        # 3. SikuliX (JAR or sikulix4python) — mandatory when enabled
        if self._sikuli:
            try:
                match = self._sikuli.find(path)
                if match:
                    return match
            except Exception:
                pass

        return None

    def find_with_threshold(
        self,
        template: str,
        threshold: float,
        screen_bgr=None,
    ) -> Optional[dict]:
        """Find with explicit lower threshold (for healing)."""
        return self.find(template, screen_bgr=screen_bgr, threshold=threshold)

    def match(self, template: str, screen_bgr=None) -> dict:
        """Find template; raise if not found. Used by generated script for replay."""
        m = self.find(template, screen_bgr=screen_bgr)
        if not m:
            raise FileNotFoundError(f"Template not found: {template}")
        return m
