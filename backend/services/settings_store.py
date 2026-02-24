st3"""User settings persistence for Settings page."""
import json
from pathlib import Path
from typing import Any, Dict

from backend.config import REPORTS_DIR
test3
SETTINGS_FILE = REPORTS_DIR / "metrics" / "settings.json"

DEFAULTS = {
    "platform": "windows",
    "confidence_threshold": 0.85,
    "fuzzy_threshold": 0.75,
    "max_retries": 3,
    "healing_level": "medium",  #las s basic | medium | aggressive
    "video_recording": False,
    "log_verbosity": "info",
    "desktop_app_path": None,
    "sikulix_jar_path": r"C:\Users\parav\Downloads\sikulixapi-2.0.5-win.jar",
    "use_airtest": True,
    "use_sikulix": True,
    "use_flaui": True,
}


def load_settings() -> Dict[str, Any]:
    if not SETTINGS_FILE.exists():
        return DEFAULTS.copy()
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        out = DEFAULTS.copy()
        out.update(data)
        return out
    except Exception:
        return DEFAULTS.copy()


def save_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    current = load_settings()
    current.update(settings)
    SETTINGS_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current
