r"""
Run Ginger by Amdocs test case with retries until success; write report.
Usage (from project root, with .venv):
  .\.venv\Scripts\python.exe scripts/run_ginger_test.py
"""
import json
import os
import sys
import time
from pathlib import Path

# Project root
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Prefer Tesseract from common Windows paths so OCR steps work
def _ensure_tesseract():
    try:
        import pytesseract
        for path in (
            os.environ.get("TESSERACT_CMD"),
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ):
            if path and Path(path).exists():
                pytesseract.pytesseract.tesseract_cmd = path
                return True
        pytesseract.pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False

if not _ensure_tesseract():
    print(
        "Tesseract is required for OCR-based steps but was not found.\n"
        "Install from https://github.com/UB-Mannheim/tesseract/wiki and add it to PATH,\n"
        "or set TESSERACT_CMD to the full path of tesseract.exe.",
        file=sys.stderr,
    )
    sys.exit(1)

# Test case and report paths
TESTCASE_PATH = ROOT / "testcases" / "Ginger_TC_CreateSolution.json"
REPORTS_DIR = ROOT / "reports"
REPORT_JSON = REPORTS_DIR / "ginger_test_report.json"
REPORT_TXT = REPORTS_DIR / "ginger_test_report.txt"
MAX_RETRIES = 10
SINGLE_ATTEMPT = False  # set True when --once


def find_ginger_exe():
    try:
        from scripts.find_ginger import find_ginger_exe as _find
        return _find()
    except Exception:
        pass
    roots = [
        Path(os.environ.get("ProgramFiles", "C:\\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
    ]
    for root in roots:
        if not root.exists():
            continue
        try:
            for path in root.rglob("*.exe"):
                if "ginger" in path.name.lower() and "unins" not in path.name.lower():
                    return str(path)
        except (OSError, PermissionError):
            continue
    return None


def launch_ginger(exe_path: str):
    if sys.platform == "win32":
        os.startfile(exe_path)
    else:
        import subprocess
        subprocess.Popen([exe_path], start_new_session=True)
    time.sleep(8)  # allow app to open and UI to load


def bring_ginger_to_foreground():
    """Bring Ginger window to front so OCR and screenshots see it. Windows only."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        found = []

        def enum_cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd) + 1
            buf = ctypes.create_unicode_buffer(length)
            user32.GetWindowTextW(hwnd, buf, length)
            title = buf.value or ""
            if "ginger" in title.lower() and "amdocs" in title.lower():
                found.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), None)
        if found:
            user32.ShowWindow(found[0], 9)  # SW_RESTORE
            user32.SetForegroundWindow(found[0])
            time.sleep(1.5)
    except Exception:
        pass


def get_ginger_window_rect():
    """Return (left, top, right, bottom) of Ginger window in screen coords, or None. Windows only."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        found = []

        def enum_cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd) + 1
            buf = ctypes.create_unicode_buffer(length)
            user32.GetWindowTextW(hwnd, buf, length)
            title = buf.value or ""
            if "ginger" in title.lower() and "amdocs" in title.lower():
                found.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), None)
        if not found:
            return None
        rect = ctypes.wintypes.RECT()
        user32.GetWindowRect(found[0], ctypes.byref(rect))
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:
        return None


def run_once(testcase_override=None):
    """Run one attempt. testcase_override: optional dict with id, name, steps (e.g. from LLM plan)."""
    from automation_os.supervisor.supervisor_agent import SupervisorAgent
    from automation_os.utils.logger import get_logger
    logger = get_logger(__name__)

    if testcase_override is not None:
        testcase = testcase_override
    else:
        testcase = json.loads(TESTCASE_PATH.read_text(encoding="utf-8"))
    templates_dir = str(ROOT / "automation_os" / "templates")
    reports_dir = str(REPORTS_DIR)

    try:
        from backend.services.settings_store import load_settings
        from backend.config import SIKULIX_JAR_PATH
        settings = load_settings()
        sikulix_jar = settings.get("sikulix_jar_path") or SIKULIX_JAR_PATH
    except Exception:
        from backend.config import SIKULIX_JAR_PATH
        sikulix_jar = SIKULIX_JAR_PATH

    supervisor = SupervisorAgent(
        templates_dir=templates_dir,
        reports_dir=reports_dir,
        vision_threshold=0.85,
        use_airtest=True,
        use_sikulix=True,
        sikulix_jar_path=sikulix_jar or None,
        airtest_threshold=0.75,
    )
    # Bring Ginger to foreground before every step so we never click Cursor/other apps
    def _before_step():
        bring_ginger_to_foreground()
    # Restrict all actions to Ginger window only (search + click only inside it; never other apps)
    bring_ginger_to_foreground()
    time.sleep(0.5)
    target_rect = get_ginger_window_rect()
    if not target_rect:
        print("Warning: Ginger window not found; run will not be restricted to Ginger only.", file=sys.stderr)
    result = supervisor.run(
        testcase,
        testcase_id=testcase.get("id", "Ginger_CreateSolution"),
        before_step_callback=_before_step,
        target_window_rect=target_rect,
    )
    return result


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    global SINGLE_ATTEMPT
    if "--once" in sys.argv:
        sys.argv.remove("--once")
        SINGLE_ATTEMPT = True

    # Optional: run from natural language (--nl "instructions" or --nl with stdin)
    testcase_override = None
    if "--nl" in sys.argv:
        idx = sys.argv.index("--nl")
        sys.argv.pop(idx)
        nl = " ".join(sys.argv[idx:]) if idx < len(sys.argv) else sys.stdin.read().strip()
        sys.argv = sys.argv[:idx]
        if not nl:
            print("Usage: run_ginger_test.py [--nl \"natural language instructions\"]", file=sys.stderr)
            sys.exit(1)
        try:
            from automation_os.agents.llm_planner import plan_from_natural_language
            steps = plan_from_natural_language(nl)
            testcase_override = {"id": "Ginger_NL", "name": "Ginger (from NL)", "steps": steps}
            print(f"Planned {len(steps)} steps from NL.")
        except Exception as e:
            print(f"LLM plan failed: {e}", file=sys.stderr)
            sys.exit(1)

    exe = find_ginger_exe()
    if not exe:
        print("Ginger exe not found. Set GINGER_EXE or add desktop_app_path in Settings (UI).", file=sys.stderr)
        print("Searched Program Files and Program Files (x86).", file=sys.stderr)
        sys.exit(1)
    print(f"Using Ginger: {exe}")
    launch_ginger(exe)
    bring_ginger_to_foreground()

    max_attempts = 1 if SINGLE_ATTEMPT else MAX_RETRIES
    for attempt in range(1, max_attempts + 1):
        print(f"\n--- Attempt {attempt}/{max_attempts} ---")
        if attempt > 1:
            bring_ginger_to_foreground()
            time.sleep(1)
        try:
            result = run_once(testcase_override=testcase_override)
            status = result.get("status", "failed")
            steps = result.get("steps", [])

            report = {
                "testcase_id": result.get("testcase_id"),
                "status": status,
                "attempt": attempt,
                "max_retries": max_attempts,
                "steps": [{"step": s.get("step"), "status": s.get("status"), "confidence": s.get("confidence")} for s in steps],
                "script_file": result.get("script_file"),
                "human_log": result.get("human_log"),
            }

            REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
            lines = [
                "Ginger by Amdocs — Test Report",
                "=" * 50,
                f"Test Case: {report['testcase_id']}",
                f"Status: {status.upper()}",
                f"Attempt: {attempt} of {max_attempts}",
                "",
                "Steps:",
            ]
            for s in report["steps"]:
                lines.append(f"  - {s['step']}: {s['status']}")
            lines.extend(["", "Human log:", "", report.get("human_log", "")])
            lines.append("")
            lines.append(f"Script: {report.get('script_file', '')}")
            REPORT_TXT.write_text("\n".join(lines), encoding="utf-8")

            print(result.get("human_log", ""))
            print(f"\nReport saved: {REPORT_JSON} and {REPORT_TXT}")

            if status == "passed":
                print("\nSUCCESS — Test passed.")
                sys.exit(0)
            print(f"\nAttempt {attempt} failed; retrying...")
            time.sleep(3)
        except Exception as e:
            print(f"Attempt {attempt} error: {e}")
            import traceback
            traceback.print_exc()
            time.sleep(3)

    print(f"\nFAILED after {max_attempts} attempt(s). Report: {REPORT_JSON}")
    sys.exit(1)


if __name__ == "__main__":
    main()
