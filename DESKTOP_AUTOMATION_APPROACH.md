# Desktop Automation — Approach & Implementation Summary

This document describes the approach and design decisions for the Desktop Automation system built so far.

---

## 1. Overview & Goals

- **Goal:** Automate desktop applications (e.g. **Ginger by Amdocs**) using a vision-first, multi-agent pipeline that finds UI elements and performs clicks/typing without hard-coded coordinates.
- **Constraints:** CPU-only (no GPU), Windows-focused, robust to UI changes via templates + OCR + healing.
- **Deliverables:** Runnable test cases, human + JSON logs, generated Python scripts, and a Control Center UI (React + Electron + FastAPI) to design tests, run them, and view reports.

---

## 2. Architecture

### 2.1 Multi-Agent Pipeline

| Agent | Role |
|-------|------|
| **Supervisor** | Orchestrates execution: loads test case → for each step, runs vision → healing → desktop → screenshot → script line. Handles `target_window_rect` and `before_step_callback`. |
| **Vision** | Finds elements: **OpenCV** (primary, CPU template matching) → **Airtest** (fuzzy) → **SikuliX** (JAR runner). Uses a single template or `ocr_only.png` with OCR. |
| **Healing** | When vision fails: lower threshold → alternate templates → **OCR** (Tesseract) → **FlaUI** (Windows UI Automation). No center-of-screen fallback (avoids random clicks). |
| **Desktop** | Performs actions: **PyAutoGUI** (click, type); optional PyWinAuto on Windows. |
| **OCR** | Text-based location using **Tesseract** (pytesseract). Preprocessing (grayscale, scale, sharpen) and phrase matching for multi-word labels. |

### 2.2 Vision-First, CPU-Only

- **OpenCV** does template matching on CPU (no CUDA). Fast on i7 13th gen.
- **Airtest** and **SikuliX** are optional fallbacks; configurable via backend settings (`use_airtest`, `use_sikulix`, `sikulix_jar_path`).
- **Tesseract** must be installed (and on PATH or set via `TESSERACT_CMD`) for OCR-based steps.

### 2.3 Execution Flow (Single Step)

1. **Before step (optional):** `before_step_callback()` — e.g. bring target app (Ginger) to foreground.
2. **Capture** screen (full or cropped to `target_window_rect`).
3. **Vision:** Try to find element by template (or skip if `ocr_only.png` and no image).
4. **Healing:** If not found, try lower threshold → alternates → OCR (with variants) → FlaUI.
5. **Validate:** If `target_window_rect` is set, ensure match coordinates lie **inside** the target window; otherwise fail the step and **do not click**.
6. **Action:** Click at (x, y); for "type" actions, click then type text.
7. **After step:** Capture screenshot, append to script builder, record result.
8. **Next step:** Optional short wait (e.g. 1.2 s) for dialogs to open, then repeat.

---

## 3. Restricting Actions to One Application (No Random Clicks)

To avoid performing actions in Cursor or other apps:

### 3.1 Target Window Rectangle

- When running tests for a specific app (e.g. Ginger), the runner obtains the app window rect `(left, top, right, bottom)` via Windows API (`GetWindowRect`).
- This rect is passed to the Supervisor as **`target_window_rect`**.

### 3.2 Search Only Inside the Target Window

- Before vision/healing, the screenshot is **cropped** to `target_window_rect`. Vision and OCR run **only on this crop**, so elements are only ever found inside the target app.
- Match coordinates from the crop are converted back to **screen** coordinates: `screen_x = left + x`, `screen_y = top + y`.

### 3.3 Click Only Inside the Target Window

- Before performing click/type, the Supervisor checks that `(x, y)` is inside `target_window_rect`. If not, the step **fails** and **no click** is performed.

### 3.4 No Center Fallback

- The healing agent **does not** use a "center of screen" fallback when `ocr_text` is provided. So we never click blindly; we only click when an element is actually found.

### 3.5 Bring App to Foreground

- The Ginger runner calls **`bring_ginger_to_foreground()`** before the run and **before each step** (via `before_step_callback`), so the target app is focused and screenshots/crops show the right UI.

---

## 4. Fixing "Unable to Find" (OCR & Timing)

- **OCR preprocessing:** Grayscale, optional scale-down for large screens, light sharpen so Tesseract reads UI text better.
- **Phrase matching:** OCR matches single words and **phrases** (e.g. "Create new solution") by concatenating consecutive words from Tesseract output.
- **OCR text variants:** Steps can specify **`ocr_text`** and optional **`ocr_text_variants`**. Healing tries: main text → derived variants (e.g. without first word, last word only) → step variants. Example: "Solution name" + variants `["Solution Name", "Name"]`.
- **Scaling coordinates:** If the image was scaled for OCR, match coordinates are scaled back to the original (crop) image size before converting to screen.
- **Dialog timing:** A short wait (e.g. 1.2 s) after each passed step so new dialogs/menus are visible before the next capture.

---

## 5. LLM Planning Agent (NL → Structured Steps)

- **Role:** Converts natural language test instructions into executable steps so the Supervisor can run them without hand-written JSON.
- **Flow:** User provides NL (e.g. “Go to Ginger … Click solution dropdown … Enter solution name as Test3 …”) → **LLM Planner** → JSON array of steps with `template`, `action`, `ocr_text`, `ocr_text_variants` → Supervisor runs them.
- **Implementation:** `automation_os/agents/llm_planner.py` — uses OpenAI or **Azure OpenAI** (via `AZURE_API_KEY`, `AZURE_ENDPOINT`, `AZURE_DEPLOYMENT` in `.env`). Prompt enforces the step schema (ocr_only.png, ocr_text, etc.).
- **API:**  
  - `POST /api/plan` — body `{ "nl_instructions": "…" }` → returns `{ "steps": [...], "count": n }`.  
  - `POST /api/run/nl` — body `{ "nl_instructions": "…" }` → plans then runs, returns `run_id`; use existing SSE stream for live updates.
- **Planner integration:** `Planner.from_natural_language(instruction)` calls the LLM planner when API keys are set; otherwise returns a single placeholder step.
- **Config:** Copy `.env.example` to `.env` and set Azure or OpenAI keys (see `.env.example`).

---

## 6. Test Case Format

- **Location:** `testcases/*.json` (or steps from LLM plan).
- **Structure:** `id`, `name`, `steps[]`. Each step: `name`, `template` (e.g. `ocr_only.png`), `action` (`click` \| `type`), optional `text`, **`ocr_text`**, optional **`ocr_text_variants`**.

---

## 7. Ginger by Amdocs Runner

- **Script:** `scripts/run_ginger_test.py`.
- **Flow:**
  1. Ensure Tesseract is available (check PATH or common Windows paths).
  2. Find Ginger exe (settings `desktop_app_path`, env `GINGER_EXE`, or search under Program Files).
  3. Launch Ginger, wait ~8 s, then **bring Ginger to foreground** and get **window rect**.
  4. Run the test case via Supervisor with **`target_window_rect`** and **`before_step_callback`** (bring Ginger to front before each step).
  5. Retry up to **10 times** until status is **passed**.
  6. Write **report:** `reports/ginger_test_report.json` and `reports/ginger_test_report.txt` (status, attempt, steps, human log, script path).

---

## 8. Folder Structure

```
Desktop_Automation/
├── automation_os/           # Core automation
│   ├── supervisor/          # SupervisorAgent, Planner, ScriptBuilder, ContextManager
│   ├── agents/              # Vision, Healing, Desktop, OCR
│   ├── tools/               # OpenCV, Airtest, SikuliX, PyAutoGUI, FlaUI, screen capture
│   ├── templates/           # Template images (e.g. .gitkeep)
│   └── utils/               # Logger, screen_capture, time_utils
├── backend/                 # FastAPI
│   ├── api/                 # main.py (routes)
│   └── services/            # runner, metrics_store, settings_store
├── frontend/                # React + Vite + TypeScript + Tailwind
│   ├── src/                 # App, pages, panels, api client
│   └── electron/            # main.js (Electron)
├── testcases/               # JSON test cases (e.g. Ginger_TC_CreateSolution.json)
├── scripts/                 # run_ginger_test.py, find_ginger.py
├── reports/                 # ginger_test_report.*, screenshots/, results/
├── run_backend.py
├── requirements.txt
├── IMPLEMENTATION_PLAN.md
└── DESKTOP_AUTOMATION_APPROACH.md  # This document
```

---

## 9. Backend (FastAPI)

- **Endpoints:** Test cases CRUD, templates list/upload, **run** (with optional desktop app launch), run status/logs/screenshots, metrics (global, agent, test case), reports, **settings** get/put.
- **Runner:** Runs test case step-by-step in a background thread; pushes events (started, step_done, finished, error) to an SSE stream for the live UI. Loads settings (e.g. SikuliX JAR path, use_airtest, use_sikulix) and passes them into the Supervisor.
- **Settings:** Stored on disk; include `sikulix_jar_path`, `desktop_app_path`, `use_airtest`, `use_sikulix`, confidence/fuzzy thresholds.

---

## 10. Frontend (Control Center)

- **Stack:** React, Vite, React Router, TypeScript, Tailwind.
- **Modules:** Dashboard, Test Case Designer, Template Library, Live Execution, Reports, Agent Metrics, Settings.
- **Layout:** 4-panel layout; routing; API client for all backend endpoints.
- **Settings UI:** Configure SikuliX JAR path, desktop app path, and vision/OCR toggles.

---

## 11. Configuration & Tools

| Item | Purpose |
|------|--------|
| **Tesseract** | Required for OCR steps. Install and add to PATH or set `TESSERACT_CMD`. |
| **SikuliX JAR** | Optional; default path in `backend/config.py`; overridable in Settings. Prefer `sikulixapi-2.0.5-win.jar` for headless/API use. |
| **Java** | Required if using SikuliX (for `java -jar ...`). |
| **Ginger exe** | Found via `desktop_app_path` (Settings), `GINGER_EXE` env, or search under Program Files. |

---

## 12. Reports & Artifacts

- **Human log:** Step names, confidence, coordinates, status (per step).
- **JSON:** Test case id, status, steps (with status/confidence), script path, human log.
- **Runnable script:** Generated Python script under `reports/results/run_<testcase_id>.py`.
- **Screenshots:** Before/after per step under `reports/screenshots/` (when not ignored by .gitignore).
- **Ginger report:** `reports/ginger_test_report.json`, `reports/ginger_test_report.txt` after `scripts/run_ginger_test.py`.

---

## 13. Summary of Key Decisions

1. **Vision-first, CPU-only** — OpenCV + optional Airtest/SikuliX; no GPU dependency.
2. **OCR for resilience** — Tesseract + preprocessing + phrase matching + text variants so UI labels can be found even when templates are missing or UI text differs slightly.
3. **Target-window-only** — Crop to app window and reject clicks outside it so automation never acts in other applications.
4. **No blind clicks** — No center-of-screen fallback when OCR text is set; step fails if element not found.
5. **Foreground + timing** — Bring target app to front before each step; short wait after steps so dialogs are visible.
6. **Retries and report** — Ginger runner retries until pass or max attempts; writes a single report for the run.
7. **LLM for NL → steps** — Natural language test cases are converted into structured steps (templates, OCR labels, actions) by an LLM Planner (OpenAI or Azure OpenAI) so users can say “Click solution dropdown … Enter name Test3” and the system executes without hand-written JSON.

This approach keeps automation reliable, safe (no random actions in other apps), and maintainable (JSON or NL test cases, configurable tools, and a clear pipeline from LLM plan → vision to action).
