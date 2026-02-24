"""
Healing Agent — retry, alternate templates, lower threshold, OCR, FlaUI (Windows), coordinate scan.
"""
import sys
from pathlib import Path
from typing import List, Optional

from automation_os.agents.vision_agent import VisionAgent
from automation_os.utils.screen_capture import capture_screen

_ocr_agent = None
try:
    from automation_os.agents.ocr_agent import OCRAgent
    _ocr_agent = OCRAgent()
except Exception:
    pass

_flaui_wrapper = None
if sys.platform == "win32":
    try:
        from automation_os.tools.flaui_wrapper import FlaUIWrapper
        _flaui_wrapper = FlaUIWrapper()
    except Exception:
        pass


class HealingAgent:
    """Recovery when VisionAgent.find() fails."""

    def __init__(
        self,
        vision: VisionAgent,
        lower_threshold: float = 0.70,
        alternate_suffixes: Optional[List[str]] = None,
    ):
        self.vision = vision
        self.lower_threshold = lower_threshold
        self.alternate_suffixes = alternate_suffixes or ["_alt", "_2", "_v2", "-alt"]

    def _alternate_paths(self, template_path: str) -> List[str]:
        """Generate possible alternate template paths."""
        p = Path(template_path)
        stem, suffix = p.stem, p.suffix
        base = p.parent
        out = [template_path]
        for alt in self.alternate_suffixes:
            candidate = base / f"{stem}{alt}{suffix}"
            if candidate.exists():
                out.append(str(candidate))
        return out

    def recover(
        self,
        template: str,
        ocr_text: Optional[str] = None,
        screen_bgr=None,
        ocr_text_variants: Optional[List[str]] = None,
    ) -> Optional[dict]:
        """
        Try to recover element: lower threshold → alternate templates → OCR → coordinate scan.
        ocr_text: if provided, try to find this text via OCR when image match fails.
        ocr_text_variants: optional extra strings to try (e.g. "Solution Name" when label differs).
        """
        if screen_bgr is None:
            screen_bgr = capture_screen()

        # 1. Lower confidence threshold
        match = self.vision.find_with_threshold(template, self.lower_threshold, screen_bgr=screen_bgr)
        if match:
            return match

        # 2. Alternate templates
        resolved = self.vision._resolve_template(template)
        for alt_path in self._alternate_paths(resolved):
            if alt_path == resolved:
                continue
            if not Path(alt_path).exists():
                continue
            match = self.vision.find(alt_path, screen_bgr=screen_bgr, threshold=self.lower_threshold)
            if match:
                return match

        # 3. OCR fallback — try main text, then derived variants, then step's ocr_text_variants
        all_ocr_strings = []
        if ocr_text:
            all_ocr_strings.append(ocr_text.strip())
            parts = ocr_text.strip().split()
            if len(parts) > 1:
                all_ocr_strings.append(" ".join(parts[1:]))
                all_ocr_strings.append(parts[-1])
        for extra in ocr_text_variants or []:
            s = (extra or "").strip()
            if s and s not in all_ocr_strings:
                all_ocr_strings.append(s)
        if _ocr_agent and all_ocr_strings:
            for variant in all_ocr_strings:
                if not variant:
                    continue
                match = _ocr_agent.find_text(screen_bgr, variant, partial=True)
                if match:
                    return match

        # 4. FlaUI fallback (Windows): find by name/automation id
        if ocr_text and _flaui_wrapper:
            match = _flaui_wrapper.find_by_name(ocr_text, partial=True)
            if match:
                return match

        # 5. No center-of-screen fallback — never click blindly (stops random actions in other apps)
        return None
