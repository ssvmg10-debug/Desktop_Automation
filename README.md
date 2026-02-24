# Desktop Automation OS

Multi-agent desktop automation: **vision-first** template matching (OpenCV, CPU-only), desktop actions (PyAutoGUI/PyWinAuto), healing (retry, OCR, alternates), and runnable script generation.

## Hardware

- **CPU-only:** No GPU required. OpenCV runs on CPU (ideal for i7 13th gen, 32 GB RAM, Intel UHD).
- Template matching is fast on CPU; GPU often adds transfer overhead for small/medium images.

## Quick start

```bash
# From project root (Desktop_Automation)
pip install -r requirements.txt
python -m automation_os.main
# Or with a test case file:
python -m automation_os.main tests/example_testcase.json
```

## Outputs

1. **Human-readable log** — step names, confidence, coordinates, status.
2. **JSON result** — testcase_id, status, steps, script_file.
3. **Runnable Python script** — saved to `reports/results/run_TC001.py`. Run from project root:  
   `python reports/results/run_TC001.py`

## Template images

Place PNG templates in `automation_os/templates/` (e.g. `new_button.png`, `flow_name_field.png`, `create_button.png`). The test case JSON references them by filename.

## Vision and automation backends (Airtest, SikuliX, FlaUI)

- **Airtest** — Fuzzy template matching. Install: `pip install -U airtest`. Used after OpenCV when enabled in settings.
- **SikuliX** — Image-based recognition via JAR. Use **sikulixapi-2.0.5-win.jar** (recommended for headless/API use) or sikulixide-2.0.5.jar. Default path: `C:\Users\parav\Downloads\sikulixapi-2.0.5-win.jar`. Set in backend config or Settings → SikuliX JAR path. Java must be on PATH.
- **FlaUI** — Windows UI Automation. Install: `pip install flaui-uiautomation-wrapper` (Windows only). Used in healing to find elements by name when template/OCR fail.

## Control Center UI (React + Electron)

The UI lets you manage test cases, upload templates, run tests with a live execution feed, and download the generated script.

### Run the UI

1. **Start the API backend** (from project root):
   ```bash
   pip install -r requirements.txt
   python run_backend.py
   ```
   Backend runs at `http://localhost:8000`.

2. **Option A — Browser:** Run the React app and open in browser:
   ```bash
   cd frontend && npm install && npm run dev
   ```
   Open `http://localhost:5173`. Set `VITE_API_URL=http://localhost:8000` if the API is on another host.

3. **Option B — Desktop app (Electron):**
   ```bash
   cd frontend && npm install && npm run electron:dev
   ```
   This starts Vite and Electron; the window loads the same UI. Ensure the backend is running.

### UI modules (sidebar navigation)

| Route | Module | Description |
|-------|--------|-------------|
| `/` | **Dashboard** | Total runs, pass/fail, avg confidence, healing rate, recent runs |
| `/tests` | **Test Cases** | List test cases; add new; open designer |
| `/tests/:id` | **Test Case Designer** | Step-by-step editor, template picker, action (click/type), reorder steps, Save, Run test |
| `/templates` | **Template Library** | List templates, upload PNG/JPG |
| `/run/:runId` | **Live Execution View** | Timeline, script tab, screenshots tab; SSE stream; Stop; download script |
| `/reports` | **Reports & Artifacts** | Table of all runs (status, duration, confidence); link to run view |
| `/metrics` | **Agent Metrics** | Global + VisionAgent + HealingAgent + DesktopAgent metrics |
| `/settings` | **Settings** | Platform, confidence/fuzzy thresholds, max retries, healing level, log verbosity, desktop app path |

### Backend API (FastAPI)

- **Test cases:** `GET/POST/PUT /api/testcases`, `GET /api/testcases/{id}`
- **Templates:** `GET /api/templates`, `GET /api/templates/{filename}`, `POST /api/templates/upload`
- **Execution:** `POST /api/run` or `POST /api/run_test`, `GET /api/run/{id}/stream` (SSE), `GET /api/run/{id}/result`, `GET /api/run_status/{id}`, `GET /api/run_logs/{id}`, `GET /api/run_screenshots/{id}`, `POST /api/run/stop`
- **Metrics:** `GET /api/metrics/global`, `GET /api/metrics/agent`, `GET /api/metrics/testcase/{id}`
- **Reports:** `GET /api/reports/runs`
- **Settings:** `GET /api/settings`, `PUT /api/settings`

### Execution flow (like Playwright for desktop)

1. Click **Run test** → backend starts the run and streams events (SSE).
2. Timeline shows each step with status (✔ / ✗) and confidence.
3. Screenshots (before/after) and script update as steps complete.
4. Optional: set `DESKTOP_APP_PATH` in `backend/config.py` to launch an app (e.g. Ginger) before the run.

## Implementation plan

See [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for phases, tool stack, and folder structure.