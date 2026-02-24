# Desktop Automation OS — End-to-End Implementation Plan
Test3## Hardware Consideration: CPU-Only (No GPU)

**Your setup:** i7 13th gen, 32 GB RAM, Intel UHD Graphics (shared memory).

- **OpenCV:** Runs on **CPU only** by default. No CUDA/GPU build required.
- **Performance:** Template matching on CPU is typically **0.1–2 ms per match** on modern i7; GPU often adds transfer overhead and is slower for small/medium templates.
- **Decision:** Use standard `opencv-python` (CPU). No `opencv-contrib` GPU modules. Ideal for i7 13th gen + 32 GB RAM.
- **Optional:** For very large screens or many scales, wt e use multi-scale loop on CPU; still fast on your hardware.

---

## Phase 1: Foundation (Week 1)

| Task | Deliverable | Owner |
|------|-------------|--------|
| Project structure | `automation_os/` with all folders | — |
| Utils | `logger.py`, `screen_capture.py`, `time_utils.py` | — |
| Dependencies | `requirements.txt` (OpenCV, PyAutoGUI, PyWinAuto, etc.) | — |
| OpenCV engine | CPU-only template matching, confidence, multi-scale | — |
| Screen capture | Full screen + region capture to file/memory | — |

---

## PhafTest3ststns Tt3se 2: Tools Layer (Week 1–2)

| Task | Deliverable | Notes |
|------|-------------|--------|
| PyAutoGUI wrapper | `tools/pyautogui_wrapper.py` | click, type, move, scroll |
| PyWinAuto wrapper | `tools/pywinauto_wrapper.py` | Windows only; control-based fallback |
| OpenCV engine | `tools/opencv_engine.py` | match_template, multi-scale, threshold |
| SikuliX wrapper | `tools/sikulix_wrapper.py` | Optional; subprocess or sikulix4python |
| AirTest wrapper | `tools/airtest_wrapper.py` | Optional; fuzzy match fallback |

---

## Phase 3: Agents (Week 2)

| Task | Deliverable | Notes |
|--test3----|-------------|--------|
| OCR agent | `agents/ocr_agent.py` | Tesseract/TrOCR text detection |
| Vision agent | `agents/vision_agent.py` | OpenCV → AirTest → SikuliX chain; OCR fallback |
| Desktop agent | `agents/desktop_agent.py` | PyAutoGUI primary; PyWinAuto on Windows |
| Healing agent | `agents/healing_agent.py` | Retry, alternate templates, lower threshold, OCR, grid scan |

---

## Phase 4: Supervisor & Orchestration (Week 2–3)

| Task | Deliverable | Notes |
|------|-------------|--------|
| Planner | `supervisor/planner.py` | Parse NL/JSON → structured steps |
| Script builder | `supervisor/script_builder.py` | Generate runnable Python script |
| Context manager | `supervisor/context_manager.py` | Execution context, step index |
| Supervisor agent | `supervisor/supervisor_agent.py` | Orchestrate vision → healing → desktop; screenshots; script + JSON |

---

## Phase 5: Reporting & Entrypoint (Week 3)

| Task | Deliverable | Notes |
|------|-------------|--------|
| Logger & reporter | Screenshots before/after; JSON result; human log | In supervisor + utils |
| Main entrypoint | `main.py` | Load test case → run supervisor → output script + JSON + log |
| Example test case | `tests/example_testcase.json` or inline | "Click New", "Type MyFlow", "Click Create" |

---

## Phase 6: Validation & Script Artifact

| Task | Deliverable |
|------|-------------|
| Run example | `python main.py` → human log + JSON + `reports/run_TC001.py` |
| Runnable script | Generated script uses `VisionAgent` + `DesktopAgent`; executable as standalone |

---

## Tool Stack (CPU-Friendly)

| Layer | Tool | Role |
|-------|------|------|
| Vision (primary) | OpenCV (CPU) | Template matching, multi-scale, confidence |
| Vision (fallback) | AirTest / SikuliX | Fuzzy / robust match when OpenCV fails |
| OCR | Tesseract / pytesseract | Text-based location for healing |
| Action | PyAutoGUI | Click, type, move (all platforms) |
| Action (Windows) | PyWinAuto | Control-based when available |
| Healing | OpenCV + OCR + alternates + grid | Lower threshold, alternates, OCR, coordinate scan |

---

## Folder Structure (Production)

```
automation_os/
├── supervisor/
│   ├── __init__.py
│   ├── supervisor_agent.py
│   ├── planner.py
│   ├── script_builder.py
│   └── context_manager.py
├── agents/
│   ├── __init__.py
│   ├── desktop_agent.py
│   ├── vision_agent.py
│   ├── healing_agent.py
│   └── ocr_agent.py
├── tools/
│   ├── __init__.py
│   ├── pyautogui_wrapper.py
│   ├── pywinauto_wrapper.py
│   ├── sikulix_wrapper.py
│   ├── airtest_wrapper.py
│   └── opencv_engine.py
├── templates/          # new_button.png, settings_icon.png, ...
├── reports/
│   ├── screenshots/
│   └── results/
├── utils/
│   ├── __init__.py
│   ├── logger.py
│   ├── screen_capture.py
│   └── time_utils.py
└── main.py
```

---

## Execution Flow (Single Step)

1. **Supervisor** loads step (e.g. template `new_button.png`).
2. **VisionAgent** finds element (OpenCV → optional AirTest/SikuliX).
3. If not found → **HealingAgent** (lower threshold, alternates, OCR, grid).
4. **DesktopAgent** performs action (click/type) at coordinates.
5. **Supervisor** captures before/after screenshot, appends to ScriptBuilder, records result.
6. Repeat for all steps; then **ScriptBuilder** emits full runnable Python script.

---

## Output Artifacts

1. **Human-readable log** — step names, confidence, coordinates, status.
2. **JSON trace** — testcase_id, steps[], script path, status.
3. **Runnable Python script** — `from agents...; def run(): ...` saved to `reports/run_TC001.py`.

---

## Phase 7: Control Center UI (Implemented)

| Component | Deliverable | Notes |
|-----------|-------------|--------|
| Backend API | `backend/api/main.py`, `backend/services/runner.py` | FastAPI: test cases CRUD, templates list/upload, run with SSE stream |
| Runner | Step-by-step execution, optional desktop app launch | Events: step_done, finished, error; queue per run_id for SSE |
| Frontend | `frontend/` React + Vite + TypeScript + Tailwind | 4-panel layout: Left (test cases, templates), Center (step editor), Right (execution), Bottom (Run/Stop/Save) |
| Electron | `frontend/electron/main.js` | Desktop app; loads Vite dev or built dist |

**UI flow:** User selects test case → edits steps (template, action, text) → Run test → live timeline, screenshots, generated script; Download script when done.
