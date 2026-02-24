"""Backend configuration — paths and app settings."""
from pathlib import Path

# Project root (parent of backend/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
AUTOMATION_OS_ROOT = PROJECT_ROOT / "automation_os"
TEMPLATES_DIR = AUTOMATION_OS_ROOT / "templates"
REPORTS_DIR = PROJECT_ROOT / "reports"
TESTCASES_DIR = PROJECT_ROOT / "testcases"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"
RESULTS_DIR = REPORTS_DIR / "results"

# Ensure dirs exist
for d in (TEMPLATES_DIR, REPORTS_DIR, TESTCASES_DIR, SCREENSHOTS_DIR, RESULTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Optional: path to desktop app to launch before run (e.g. Ginger)
DESKTOP_APP_PATH: str | None = None  # e.g. r"C:\Program Files\Ginger\Ginger.exe"

# SikuliX: path to JAR (mandatory for SikuliX vision fallback).
# Prefer sikulixapi-2.0.5-win.jar for programmatic/headless use; sikulixide-2.0.5.jar also supports -r.
# Override via Settings UI or settings.json "sikulix_jar_path".
SIKULIX_JAR_PATH: str = r"C:\Users\parav\Downloads\sikulixapi-2.0.5-win.jar"
