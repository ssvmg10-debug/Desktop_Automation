"""
FastAPI app — test cases, templates, execution with SSE, results.
"""
import json
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional

from backend.config import (
    PROJECT_ROOT,
    TEMPLATES_DIR,
    REPORTS_DIR,
    TESTCASES_DIR,
    SCREENSHOTS_DIR,
    RESULTS_DIR,
)
from backend.services.runner import (
    run_test_case,
    request_stop,
    get_run_result,
    get_run_events,
    get_event_queue,
    _run_queues,
)
from backend.services.metrics_store import (
    get_runs_index,
    get_run_summary,
    get_global_metrics,
    get_agent_metrics,
    get_testcase_metrics,
)
from backend.services.settings_store import load_settings, save_settings

app = FastAPI(title="Automation OS API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Schemas ---
class TestCaseCreate(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    steps: list


class RunRequest(BaseModel):
    testcase_id: Optional[str] = None
    testcase: Optional[dict] = None  # if provided, use this; else load by testcase_id


class PlanRequest(BaseModel):
    nl_instructions: str  # Natural language test case


class RunNLRequest(BaseModel):
    nl_instructions: str  # Natural language → LLM plan → run


# --- Test cases ---
@app.get("/api/testcases")
def list_testcases():
    """List all test case JSON files."""
    out = []
    for f in TESTCASES_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            out.append({
                "id": data.get("id", f.stem),
                "name": data.get("name", f.stem),
                "filename": f.name,
                "steps_count": len(data.get("steps", [])),
            })
        except Exception:
            pass
    return out


@app.get("/api/testcases/{testcase_id}")
def get_testcase(testcase_id: str):
    """Load one test case by id (filename without .json)."""
    path = TESTCASES_DIR / f"{testcase_id}.json"
    if not path.exists():
        # try by id inside files
        for f in TESTCASES_DIR.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                if data.get("id") == testcase_id:
                    return data
            except Exception:
                pass
        raise HTTPException(404, "Test case not found")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/testcases")
def create_testcase(body: TestCaseCreate):
    """Create or overwrite a test case file."""
    tid = body.id or "TC_new"
    path = TESTCASES_DIR / f"{tid}.json"
    data = {"id": tid, "name": body.name or tid, "steps": body.steps or []}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


@app.put("/api/testcases/{testcase_id}")
def save_testcase(testcase_id: str, body: dict):
    """Save full test case."""
    path = TESTCASES_DIR / f"{testcase_id}.json"
    path.write_text(json.dumps(body, indent=2), encoding="utf-8")
    return body


# --- Templates ---
@app.get("/api/templates")
def list_templates():
    """List template image filenames."""
    out = []
    for f in TEMPLATES_DIR.glob("*"):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp"):
            out.append({"name": f.name, "path": str(f)})
    return out


@app.get("/api/templates/{filename}")
def get_template_file(filename: str):
    """Serve template image."""
    path = TEMPLATES_DIR / filename
    if not path.exists():
        raise HTTPException(404, "Template not found")
    return FileResponse(path, media_type="image/png")


@app.post("/api/templates/upload")
async def upload_template(file: UploadFile = File(...)):
    """Upload template image."""
    name = file.filename or "template.png"
    if not name.lower().endswith((".png", ".jpg", ".jpeg", ".bmp")):
        name = name + ".png"
    path = TEMPLATES_DIR / name
    content = await file.read()
    path.write_bytes(content)
    return {"name": name, "path": str(path)}


# --- LLM Plan (NL → structured steps) ---
@app.post("/api/plan")
def plan_from_nl(body: PlanRequest):
    """Convert natural language test case into structured steps (LLM Planner)."""
    try:
        from automation_os.agents.llm_planner import plan_from_natural_language
        steps = plan_from_natural_language(body.nl_instructions)
        return {"steps": steps, "count": len(steps)}
    except RuntimeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"LLM planning failed: {e}")


# --- Execution from NL (plan then run) ---
@app.post("/api/run/nl")
def run_from_nl(body: RunNLRequest):
    """Convert NL to steps via LLM, then run. Returns run_id. Use stream for SSE."""
    try:
        from automation_os.agents.llm_planner import plan_from_natural_language
        steps = plan_from_natural_language(body.nl_instructions)
    except RuntimeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"LLM planning failed: {e}")
    testcase = {"id": "NL_run", "name": "NL test case", "steps": steps}
    run_id = run_test_case(testcase, testcase_id="NL_run")
    return {"run_id": run_id, "testcase_id": "NL_run", "steps_count": len(steps)}


# --- Execution (alias for UI spec) ---
@app.post("/api/run_test")
def run_test(body: RunRequest):
    """Alias for POST /api/run — start test execution."""
    return start_run(body)


# --- Execution ---
@app.post("/api/run")
def start_run(body: RunRequest):
    """Start a test run. Returns run_id. Use GET /api/run/{run_id}/stream for SSE."""
    if body.testcase:
        testcase = body.testcase
        testcase_id = body.testcase_id or testcase.get("id")
    else:
        if not body.testcase_id:
            raise HTTPException(400, "Provide testcase_id or testcase body")
        testcase = get_testcase(body.testcase_id)
        testcase_id = body.testcase_id
    run_id = run_test_case(testcase, testcase_id=testcase_id)
    return {"run_id": run_id, "testcase_id": testcase_id}


@app.post("/api/run/stop")
def stop_run():
    """Request stop of current run."""
    request_stop()
    return {"ok": True}


@app.get("/api/run/{run_id}/stream")
def stream_run(run_id: str):
    """SSE stream of run events (step_done, finished, error)."""
    if run_id not in _run_queues:
        # Run may have finished before client connected; send stored events
        events = get_run_events(run_id)
        if not events:
            raise HTTPException(404, "Run not found or no events")

        def gen():
            for ev in events:
                yield f"data: {json.dumps(ev)}\n\n"
        return StreamingResponse(gen(), media_type="text/event-stream")
    q = _run_queues[run_id]

    def event_stream():
        try:
            while True:
                ev = get_event_queue(run_id, timeout=1.0)
                if ev is None:
                    continue
                yield f"data: {json.dumps(ev)}\n\n"
                if ev.get("type") in ("finished", "error", "stopped"):
                    break
        except GeneratorExit:
            pass

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/run/{run_id}/result")
def run_result(run_id: str):
    """Get final run result (after run finished)."""
    r = get_run_result(run_id)
    if not r:
        raise HTTPException(404, "Run not found or not finished")
    return r


@app.get("/api/run_status/{run_id}")
def run_status(run_id: str):
    """Get run status (summary). Use run_result for full result."""
    r = get_run_result(run_id)
    if r:
        return {"run_id": run_id, "status": r.get("status"), "testcase_id": r.get("testcase_id"), "steps": len(r.get("steps", []))}
    summary = get_run_summary(run_id)
    if summary:
        return {"run_id": run_id, "status": summary.get("status"), "testcase_id": summary.get("testcase_id"), "steps_count": summary.get("steps_count")}
    raise HTTPException(404, "Run not found")


@app.get("/api/run_logs/{run_id}")
def run_logs(run_id: str):
    """Get execution events/logs for a run."""
    events = get_run_events(run_id)
    if not events:
        raise HTTPException(404, "Run not found or no logs")
    return {"run_id": run_id, "events": events}


@app.get("/api/run_screenshots/{run_id}")
def run_screenshots(run_id: str):
    """Get list of screenshot paths for a run (from result steps)."""
    r = get_run_result(run_id)
    if not r:
        raise HTTPException(404, "Run not found")
    steps = r.get("steps", [])
    out = []
    for s in steps:
        if s.get("before"):
            out.append({"step": s.get("index"), "type": "before", "path": s["before"]})
        if s.get("after"):
            out.append({"step": s.get("index"), "type": "after", "path": s["after"]})
    return {"run_id": run_id, "screenshots": out}


# --- Reports / artifacts ---
@app.get("/api/screenshots/{path:path}")
def get_screenshot(path: str):
    """Serve screenshot by path (e.g. step_1_before.png)."""
    full = SCREENSHOTS_DIR / path
    if not full.exists():
        full = Path(path)
    if not full.exists():
        raise HTTPException(404, "Screenshot not found")
    return FileResponse(full, media_type="image/png")


@app.get("/api/results/{path:path}")
def get_result_file(path: str):
    """Serve result file (e.g. run_TC_001.py)."""
    # path can be just filename from frontend
    full = RESULTS_DIR / path
    if not full.exists():
        full = Path(path)
    if not full.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(
        full,
        media_type="text/x-python",
        filename=path.split("/")[-1].split("\\")[-1],
    )


# --- Metrics ---
@app.get("/api/metrics/global")
def metrics_global():
    """Global dashboard metrics."""
    return get_global_metrics()


@app.get("/api/metrics/agent")
def metrics_agent():
    """Agent-level metrics (Vision, Healing, Desktop)."""
    return get_agent_metrics()


@app.get("/api/metrics/testcase/{testcase_id}")
def metrics_testcase(testcase_id: str):
    """Per-test-case metrics."""
    return get_testcase_metrics(testcase_id)


@app.get("/api/reports/runs")
def reports_runs(limit: int = 100):
    """List recent runs for Reports page."""
    return {"runs": get_runs_index(limit=limit)}


# --- Config (optional) ---
@app.get("/api/settings")
def get_settings():
    return load_settings()


@app.put("/api/settings")
def put_settings(body: dict):
    return save_settings(body)


@app.get("/api/config")
def get_config():
    return {
        "templates_dir": str(TEMPLATES_DIR),
        "reports_dir": str(REPORTS_DIR),
        "testcases_dir": str(TESTCASES_DIR),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
