"""
Screen capture utilities — full screen and region.
CPU-friendly; no GPU required.
"""
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np

try:
    import pyautogui
except ImportError:
    pyautogui = None


def capture_screen(
    region: Optional[Tuple[int, int, int, int]] = None,
    save_path: Optional[Union[str, Path]] = None,
) -> np.ndarray:
    """
    Capture screen (full or region). Returns BGR numpy array for OpenCV.
    Optionally save to file.
    """
    if pyautogui is None:
        raise RuntimeError("pyautogui is required for screen capture. Install with: pip install pyautogui")

    if region:
        x, y, w, h = region
        screenshot = pyautogui.screenshot(region=(x, y, w, h))
    else:
        screenshot = pyautogui.screenshot()

    # PIL to BGR numpy (OpenCV format)
    frame = np.array(screenshot)
    frame = frame[:, :, ::-1].copy()  # RGB -> BGR

    if save_path:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        import cv2
        cv2.imwrite(str(path), frame)

    return frame


def capture_region(
    x: int, y: int, width: int, height: int,
    save_path: Optional[Union[str, Path]] = None,
) -> np.ndarray:
    """Capture a rectangular region. Returns BGR numpy array."""
    return capture_screen(region=(x, y, width, height), save_path=save_path)
