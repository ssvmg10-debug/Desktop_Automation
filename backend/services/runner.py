"""
Execution runner — runs supervisor step-by-step and pushes events for SSE/live UI.
Supports optional desktop app launch and stop flag.
"""
import sys
import threading
import time
import uuid
from pathlib import Path
from queue import Empty, Queue
from typing import Any, Dict, Optional

# Add project root for automation_os imports
_BACKEND = Path(__file__).resolve().parent.parent
_ROOT = _BACKEND.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from automation_os.supervisor.supervisor_agent import SupervisorAgent
from automation_os.utils.screen_capture import capture_screen

from backend.config import REPORTS_DIR, TEMPLATES_DIR, DESKTOP_APP_PATH


# In-memory state for current run (for SSE and stop)
_current_run_id: Optional[str] = None
_stop_requested = False
_run_events: Dict[str, list] = {}
_run_results: Dict[str, Dict[str, Any]] = {}
_run_queues: Dict[str, Queue] = {}  # run_id -> Queue for SSE


def _emit(run_id: str, event: Dict[str, Any]) -> None:
    if run_id not in _run_events:
        _run_events[run_id] = []
    _run_events[run_id].append(event)
    if run_id in _run_queues:
        try:
            _run_queues[run_id].put_nowait(event)
        except Exception:
            pass


def get_run_events(run_id: str) -> list:
    return _run_events.get(run_id, [])


def register_sse_queue(run_id: str) -> Queue:
    q = Queue()
    _run_queues[run_id] = q
    return q


def unregister_sse_queue(run_id: str) -> None:
    _run_queues.pop(run_id, None)


def get_event_queue(run_id: str, timeout: float = 30.0) -> Any:
    """Get next event from run's queue (for SSE). Returns None on timeout or if run finished."""
    q = _run_queues.get(run_id)
    if not q:
        return None
    try:
        return q.get(timeout=timeout)
    except Empty:
        return None


def get_run_result(run_id: str) -> Optional[Dict[str, Any]]:
    return _run_results.get(run_id)


def request_stop() -> None:
    global _stop_requested
    _stop_requested = True


def clear_stop() -> None:
    global _stop_requested
    _stop_requested = False


def _launch_desktop_app() -> bool:
    if not DESKTOP_APP_PATH or not Path(DESKTOP_APP_PATH).exists():
        return False
    try:
        import os
        import subprocess
        if sys.platform == "win32":
            os.startfile(DESKTOP_APP_PATH)
        else:
            subprocess.Popen([DESKTOP_APP_PATH], start_new_session=True)
        return True
    except Exception:
        return False


def run_test_case(
    testcase: Dict[str, Any],
    testcase_id: Optional[str] = None,
    run_id: Optional[str] = None,
) -> str:
    """
    Run test case in a background thread; events are pushed to _run_events[run_id].
    Returns run_id. Caller can poll or subscribe to SSE for run_id.
    """
    global _current_run_id, _stop_requested
    run_id = run_id or str(uuid.uuid4())
    _current_run_id = run_id
    _stop_requested = False
    _run_events[run_id] = []
    _run_results[run_id] = {}
    _run_queues[run_id] = Queue()

    start_time = time.time()

    def _run() -> None:
        global _stop_requested
        try:
            _emit(run_id, {"type": "started", "run_id": run_id})

            if DESKTOP_APP_PATH and _launch_desktop_app():
                _emit(run_id, {"type": "app_launched", "path": DESKTOP_APP_PATH})
                import time
                time.sleep(2)  # allow app to open

            try:
                from backend.services.settings_store import load_settings
                from backend.config import SIKULIX_JAR_PATH
                settings = load_settings()
                vision_threshold = float(settings.get("confidence_threshold", 0.85))
                sikulix_jar = settings.get("sikulix_jar_path") or SIKULIX_JAR_PATH
                use_airtest = bool(settings.get("use_airtest", True))
                use_sikulix = bool(settings.get("use_sikulix", True))
                airtest_threshold = float(settings.get("fuzzy_threshold", 0.75))
            except Exception:
                from backend.config import SIKULIX_JAR_PATH
                vision_threshold = 0.85
                sikulix_jar = SIKULIX_JAR_PATH
                use_airtest = True
                use_sikulix = True
                airtest_threshold = 0.75
            supervisor = SupervisorAgent(
                templates_dir=str(TEMPLATES_DIR),
                reports_dir=str(REPORTS_DIR),
                vision_threshold=vision_threshold,
                use_airtest=use_airtest,
                use_sikulix=use_sikulix,
                sikulix_jar_path=sikulix_jar or None,
                airtest_threshold=airtest_threshold,
            )
            steps = supervisor.planner.parse(testcase)
            tid = testcase_id or testcase.get("id") or "TC_001"
            from automation_os.supervisor.context_manager import ContextManager
            context = ContextManager(testcase_id=tid, reports_dir=str(REPORTS_DIR))
            supervisor.script_builder.clear()

            results = []
            screen_bgr = capture_screen()

            for i, step in enumerate(steps):
                if _stop_requested:
                    _emit(run_id, {"type": "stopped", "message": "User stopped"})
                    break
                try:
                    res = supervisor.execute_step(step, context, screen_bgr=screen_bgr)
                    results.append(res)
                    # Event for UI: step done
                    _emit(run_id, {
                        "type": "step_done",
                        "index": res.get("index"),
                        "step": res.get("step"),
                        "status": res.get("status"),
                        "confidence": res.get("confidence"),
                        "coords": res.get("coords"),
                        "before": res.get("before"),
                        "after": res.get("after"),
                        "script_lines": supervisor.script_builder.lines.copy(),
                    })
                    if res.get("status") == "failed":
                        break
                    screen_bgr = capture_screen()
                except Exception as e:
                    results.append({
                        "step": step.get("name", "Unknown"),
                        "index": context.step_index,
                        "status": "failed",
                        "message": str(e),
                    })
                    _emit(run_id, {"type": "step_done", "index": context.step_index, "step": step.get("name"), "status": "failed", "message": str(e)})
                    break

            full_script = supervisor.script_builder.generate_script()
            script_path = context.script_output_path()
            Path(script_path).parent.mkdir(parents=True, exist_ok=True)
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(full_script)

            status = "passed" if all(r.get("status") == "passed" for r in results) else "failed"
            result = {
                "run_id": run_id,
                "testcase_id": tid,
                "status": status,
                "steps": results,
                "script": supervisor.script_builder.lines.copy(),
                "automation_script": full_script,
                "script_file": str(script_path),
            }
            _run_results[run_id] = result
            duration_sec = time.time() - start_time
            try:
                from backend.services.metrics_store import record_run
                record_run(run_id, tid, status, results, duration_sec)
            except Exception:
                pass
            _emit(run_id, {"type": "finished", "result": result})
        except Exception as e:
            duration_sec = time.time() - start_time
            _emit(run_id, {"type": "error", "message": str(e)})
            _run_results[run_id] = {"run_id": run_id, "status": "failed", "error": str(e)}
            try:
                from backend.services.metrics_store import record_run
                record_run(run_id, (testcase_id or testcase.get("id") or "unknown"), "failed", [], duration_sec)
            except Exception:
                pass

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return run_id
