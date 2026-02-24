"""
Metrics and run history storage for dashboard and reports.
Persists to JSON files under reports/metrics for durability.
"""
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.config import REPORTS_DIR

METRICS_DIR = REPORTS_DIR / "metrics"
RUNS_INDEX = METRICS_DIR / "runs_index.json"
METRICS_FILE = METRICS_DIR / "global_metrics.json"
AGENT_METRICS_FILE = METRICS_DIR / "agent_metrics.json"

METRICS_DIR.mkdir(parents=True, exist_ok=True)


def _load_json(path: Path, default: Any = None) -> Any:
    if default is None:
        default = {}
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def record_run(run_id: str, testcase_id: str, status: str, steps: List[Dict], duration_sec: float = 0) -> None:
    """Append a run to the runs index and update global/agent metrics."""
    entry = {
        "run_id": run_id,
        "testcase_id": testcase_id,
        "status": status,
        "steps_count": len(steps),
        "passed_steps": sum(1 for s in steps if s.get("status") == "passed"),
        "timestamp": time.time(),
        "duration_sec": duration_sec,
    }
    # Confidence and healing from steps
    confs = [s.get("confidence") for s in steps if s.get("confidence") is not None]
    entry["avg_confidence"] = sum(confs) / len(confs) if confs else None
    entry["healed"] = any(s.get("healing") for s in steps)

    index = _load_json(RUNS_INDEX, default={"runs": [], "by_id": {}})
    index["runs"].append(entry)
    index["runs"] = index["runs"][-500:]  # keep last 500
    index["by_id"][run_id] = entry
    _save_json(RUNS_INDEX, index)

    # Global metrics
    gm = _load_json(METRICS_FILE, default={"total_runs": 0, "passed": 0, "failed": 0, "healed_count": 0, "durations": [], "confidences": []})
    gm["total_runs"] = gm.get("total_runs", 0) + 1
    if status == "passed":
        gm["passed"] = gm.get("passed", 0) + 1
    else:
        gm["failed"] = gm.get("failed", 0) + 1
    if entry.get("healed"):
        gm["healed_count"] = gm.get("healed_count", 0) + 1
    gm.setdefault("durations", [])
    gm["durations"].append(duration_sec)
    gm["durations"] = gm["durations"][-200:]
    if entry.get("avg_confidence") is not None:
        gm.setdefault("confidences", [])
        gm["confidences"].append(entry["avg_confidence"])
        gm["confidences"] = gm["confidences"][-200:]
    _save_json(METRICS_FILE, gm)

    # Agent metrics (simplified)
    am = _load_json(AGENT_METRICS_FILE, default={"vision": [], "healing": [], "desktop": []})
    am.setdefault("vision", []).append({"run_id": run_id, "avg_confidence": entry.get("avg_confidence"), "steps": len(steps)})
    am["vision"] = am["vision"][-100:]
    am.setdefault("healing", []).append({"run_id": run_id, "healed": entry.get("healed", False)})
    am["healing"] = am["healing"][-100:]
    _save_json(AGENT_METRICS_FILE, am)


def get_runs_index(limit: int = 100) -> List[Dict[str, Any]]:
    """Recent runs for dashboard and reports."""
    index = _load_json(RUNS_INDEX, default={"runs": []})
    runs = index.get("runs", [])[-limit:]
    runs.reverse()
    return runs


def get_run_summary(run_id: str) -> Optional[Dict[str, Any]]:
    index = _load_json(RUNS_INDEX, default={"by_id": {}})
    return index.get("by_id", {}).get(run_id)


def get_global_metrics() -> Dict[str, Any]:
    gm = _load_json(METRICS_FILE, default={})
    total = gm.get("total_runs", 0)
    passed = gm.get("passed", 0)
    failed = gm.get("failed", 0)
    durations = gm.get("durations", [])
    confidences = gm.get("confidences", [])
    return {
        "total_runs": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": (passed / total * 100) if total else 0,
        "healed_count": gm.get("healed_count", 0),
        "avg_duration_sec": sum(durations) / len(durations) if durations else 0,
        "avg_confidence": sum(confidences) / len(confidences) if confidences else None,
    }


def get_agent_metrics() -> Dict[str, Any]:
    am = _load_json(AGENT_METRICS_FILE, default={})
    vision = am.get("vision", [])
    healing = am.get("healing", [])
    confs = [v.get("avg_confidence") for v in vision if v.get("avg_confidence") is not None]
    healed = sum(1 for h in healing if h.get("healed"))
    return {
        "vision": {"avg_confidence": sum(confs) / len(confs) if confs else None, "sample_count": len(vision)},
        "healing": {"healed_count": healed, "total": len(healing), "rate": (healed / len(healing) * 100) if healing else 0},
        "desktop": {"sample_count": len(am.get("desktop", []))},
    }


def get_testcase_metrics(testcase_id: str) -> Dict[str, Any]:
    index = _load_json(RUNS_INDEX, default={"runs": []})
    runs = [r for r in index.get("runs", []) if r.get("testcase_id") == testcase_id][-50:]
    if not runs:
        return {"testcase_id": testcase_id, "runs": 0}
    passed = sum(1 for r in runs if r.get("status") == "passed")
    return {
        "testcase_id": testcase_id,
        "runs": len(runs),
        "passed": passed,
        "failed": len(runs) - passed,
        "pass_rate": (passed / len(runs) * 100) if runs else 0,
    }
