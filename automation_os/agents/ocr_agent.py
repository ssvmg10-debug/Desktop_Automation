"""
OCR Agent — text-based detection for healing and text-only UI elements.
Uses Tesseract (pytesseract) when available.
"""
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import pytesseract
    import cv2
    import numpy as np
    _ocr_available = True
except ImportError:
    _ocr_available = False
    np = None


class OCRAgent:
    """Text detection on screen or image. Used when template matching fails."""

    def __init__(self, tesseract_cmd: Optional[str] = None):
        if not _ocr_available:
            raise RuntimeError(
                "OCR requires opencv-python and pytesseract. "
                "Also install Tesseract: https://github.com/tesseract-ocr/tesseract"
            )
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def _preprocess_for_ocr(self, image_bgr):
        """Preprocess BGR image for better Tesseract results (grayscale, scale, contrast)."""
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        # Optional: scale up if image is large (e.g. 4K) so text isn't tiny for Tesseract
        h, w = gray.shape[:2]
        if max(w, h) > 1920:
            scale = 1920 / max(w, h)
            new_w, new_h = int(w * scale), int(h * scale)
            gray = cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        # Slight sharpen for UI text
        kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
        gray = cv2.filter2D(gray, -1, kernel)
        return gray

    def find_text(
        self,
        image_bgr,
        text: str,
        partial: bool = True,
    ) -> Optional[dict]:
        """
        Find text on image (BGR numpy). Returns first match with coords (center) or None.
        partial: if True, match substring; else exact.
        """
        img = self._preprocess_for_ocr(image_bgr)
        data = pytesseract.pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        text_clean = text.strip().lower()
        n_boxes = len(data["text"])
        # Single-word and phrase match (up to 5 consecutive words)
        for i in range(n_boxes):
            for span in range(1, min(6, n_boxes - i + 1)):
                words = [(data["text"][i + k] or "").strip() for k in range(span)]
                if not all(w for w in words):
                    continue
                phrase = " ".join(words).lower()
                if partial and (text_clean in phrase or phrase in text_clean):
                    pass
                elif not partial and phrase == text_clean:
                    pass
                else:
                    continue
                # Bbox encompassing all words in phrase
                left = min(data["left"][i + k] for k in range(span))
                top = min(data["top"][i + k] for k in range(span))
                right = max(data["left"][i + k] + data["width"][i + k] for k in range(span))
                bottom = max(data["top"][i + k] + data["height"][i + k] for k in range(span))
                x, y, w, h = left, top, right - left, bottom - top
                cx, cy = x + w // 2, y + h // 2
                orig_h, orig_w = image_bgr.shape[:2]
                img_h, img_w = img.shape[:2]
                if (img_w, img_h) != (orig_w, orig_h):
                    sx, sy = orig_w / img_w, orig_h / img_h
                    cx, cy = int(cx * sx), int(cy * sy)
                    # Scale bbox to original image coordinates for text-anchor relative click
                    x, y = int(x * sx), int(y * sy)
                    w, h = int(w * sx), int(h * sy)
                return {
                    "coords": (cx, cy),
                    "confidence": 0.85,
                    "bbox": (x, y, w, h),
                    "text": " ".join(words),
                }
        return None

    def find_all(self, image_bgr) -> List[dict]:
        """Return all detected text regions with boxes (for debugging or scanning)."""
        if not _ocr_available:
            return []
        img = self._preprocess_for_ocr(image_bgr)
        data = pytesseract.pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        results = []
        n = len(data["text"])
        for i in range(n):
            if not (data["text"][i] or "").strip():
                continue
            x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            results.append({
                "text": data["text"][i],
                "coords": (x + w // 2, y + h // 2),
                "bbox": (x, y, w, h),
            })
        return results
