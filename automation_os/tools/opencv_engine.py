"""
OpenCV template matching engine — CPU only, no GPU.
Optimized for i7 13th gen / 32 GB RAM; works with Intel UHD.
"""
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np


class OpenCVEngine:
    """CPU-based template matching using OpenCV."""

    # TM_CCOEFF_NORMED gives 0-1 confidence; robust to brightness
    DEFAULT_METHOD = cv2.TM_CCOEFF_NORMED
    DEFAULT_THRESHOLD = 0.85

    def __init__(self, default_threshold: float = DEFAULT_THRESHOLD):
        self.default_threshold = default_threshold

    def load_template(self, template_path: str) -> np.ndarray:
        """Load template image (BGR)."""
        path = Path(template_path)
        if not path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")
        img = cv2.imread(str(path))
        if img is None:
            raise ValueError(f"Could not load image: {template_path}")
        return img

    def match(
        self,
        screen: np.ndarray,
        template: np.ndarray,
        threshold: Optional[float] = None,
        method: int = DEFAULT_METHOD,
    ) -> Optional[dict]:
        """
        Single-scale template match on screen (BGR).
        Returns dict with coords (x, y) (center of match), confidence, and bbox if above threshold.
        """
        th = threshold if threshold is not None else self.default_threshold
        h, w = template.shape[:2]
        result = cv2.matchTemplate(screen, template, method)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        # CCOEFF_NORMED: higher is better
        if method in (cv2.TM_CCOEFF_NORMED, cv2.TM_CCORR_NORMED):
            confidence = max_val
            top_left = max_loc
        else:
            confidence = 1 - min_val
            top_left = min_loc

        if confidence < th:
            return None

        center_x = top_left[0] + w // 2
        center_y = top_left[1] + h // 2
        return {
            "coords": (center_x, center_y),
            "confidence": float(confidence),
            "bbox": (top_left[0], top_left[1], w, h),
            "top_left": top_left,
        }

    def match_multiscale(
        self,
        screen: np.ndarray,
        template: np.ndarray,
        threshold: Optional[float] = None,
        scales: Optional[List[float]] = None,
    ) -> Optional[dict]:
        """
        Multi-scale template match. Tries scales (e.g. 0.8, 1.0, 1.2) for better detection.
        Returns best match above threshold.
        """
        if scales is None:
            scales = [0.9, 1.0, 1.1]
        th = threshold if threshold is not None else self.default_threshold
        best: Optional[dict] = None

        for scale in scales:
            w = max(1, int(template.shape[1] * scale))
            h = max(1, int(template.shape[0] * scale))
            resized = cv2.resize(template, (w, h), interpolation=cv2.INTER_LINEAR)
            m = self.match(screen, resized, threshold=th)
            if m and (best is None or m["confidence"] > best["confidence"]):
                best = m

        return best

    def find(
        self,
        screen: np.ndarray,
        template_path: str,
        threshold: Optional[float] = None,
        multiscale: bool = True,
    ) -> Optional[dict]:
        """
        Load template from path and find on screen.
        Returns match dict or None.
        """
        template = self.load_template(template_path)
        if multiscale:
            return self.match_multiscale(screen, template, threshold=threshold)
        return self.match(screen, template, threshold=threshold)

    def find_with_threshold(
        self,
        screen: np.ndarray,
        template_path: str,
        threshold: float,
        multiscale: bool = True,
    ) -> Optional[dict]:
        """Convenience: find with explicit threshold (e.g. for healing at 0.70)."""
        return self.find(screen, template_path, threshold=threshold, multiscale=multiscale)
