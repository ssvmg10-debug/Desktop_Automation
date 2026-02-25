const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type TestCaseSummary = { id: string; name: string; filename: string; steps_count: number };
export type TestCase = { id: string; name: string; steps: Step[] };
export type Step = { name: string; template?: string; action: string; text?: string; ocr_text?: string };
export type TemplateInfo = { name: string; path: string };
export type RunStepResult = {
  index: number;
  step: string;
  status: string;
  confidence?: number;
  coords?: [number, number];
  before?: string;
  after?: string;
  script_lines?: string[];
  message?: string;
};
export type RunResult = {
  run_id: string;
  testcase_id: string;
  status: string;
  steps: RunStepResult[];
  script?: string[];
  automation_script?: string;
  script_file?: string;
};

export type GlobalMetrics = {
  total_runs: number;
  passed: number;
  failed: number;
  pass_rate: number;
  healed_count: number;
  avg_duration_sec: number;
  avg_confidence: number | null;
};
export type AgentMetrics = {
  vision: { avg_confidence: number | null; sample_count: number };
  healing: { healed_count: number; total: number; rate: number };
  desktop: { sample_count: number };
};
export type RunSummary = {
  run_id: string;
  testcase_id: string;
  status: string;
  steps_count?: number;
  passed_steps?: number;
  timestamp?: number;
  duration_sec?: number;
  avg_confidence?: number;
  healed?: boolean;
};
export type Settings = {
  platform?: string;
  confidence_threshold?: number;
  fuzzy_threshold?: number;
  max_retries?: number;
  healing_level?: string;
  video_recording?: boolean;
  log_verbosity?: string;
  desktop_app_path?: string | null;
  sikulix_jar_path?: string | null;
  use_airtest?: boolean;
  use_sikulix?: boolean;
  use_flaui?: boolean;
};

// --- Test cases ---
export async function listTestCases(): Promise<TestCaseSummary[]> {
  const r = await fetch(`${API_BASE}/api/testcases`);
  if (!r.ok) throw new Error("Failed to list test cases");
  return r.json();
}

export async function getTestCase(id: string): Promise<TestCase> {
  const r = await fetch(`${API_BASE}/api/testcases/${id}`);
  if (!r.ok) throw new Error("Test case not found");
  return r.json();
}

export async function saveTestCase(id: string, data: TestCase): Promise<TestCase> {
  const r = await fetch(`${API_BASE}/api/testcases/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!r.ok) throw new Error("Failed to save");
  return r.json();
}

export async function createTestCase(data: { id?: string; name?: string; steps: Step[] }): Promise<TestCase> {
  const r = await fetch(`${API_BASE}/api/testcases`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!r.ok) throw new Error("Failed to create");
  return r.json();
}

// --- Templates ---
export async function listTemplates(): Promise<TemplateInfo[]> {
  const r = await fetch(`${API_BASE}/api/templates`);
  if (!r.ok) throw new Error("Failed to list templates");
  return r.json();
}

export function templateImageUrl(name: string): string {
  return `${API_BASE}/api/templates/${encodeURIComponent(name)}`;
}

export function screenshotUrl(path: string): string {
  const name = path.split(/[/\\]/).pop() || path;
  return `${API_BASE}/api/screenshots/${encodeURIComponent(name)}`;
}

export async function uploadTemplate(file: File): Promise<{ name: string }> {
  const form = new FormData();
  form.append("file", file);
  const r = await fetch(`${API_BASE}/api/templates/upload`, { method: "POST", body: form });
  if (!r.ok) throw new Error("Upload failed");
  return r.json();
}

// --- Execution ---
export async function runTest(testcaseId?: string, testcase?: TestCase): Promise<{ run_id: string; testcase_id: string }> {
  const r = await fetch(`${API_BASE}/api/run_test`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ testcase_id: testcaseId, testcase }),
  });
  if (!r.ok) throw new Error("Failed to start run");
  return r.json();
}

export async function startRun(testcaseId?: string, testcase?: TestCase): Promise<{ run_id: string; testcase_id: string }> {
  const r = await fetch(`${API_BASE}/api/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ testcase_id: testcaseId, testcase }),
  });
  if (!r.ok) throw new Error("Failed to start run");
  return r.json();
}

/** LLM: convert natural language to structured steps */
export async function planFromNL(nlInstructions: string): Promise<{ steps: Step[]; count: number }> {
  const r = await fetch(`${API_BASE}/api/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nl_instructions: nlInstructions }),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(err.detail || "Plan failed");
  }
  return r.json();
}

/** LLM: plan from NL then run; returns run_id (use runStreamUrl for SSE) */
export async function runFromNL(nlInstructions: string): Promise<{ run_id: string; testcase_id: string; steps_count: number }> {
  const r = await fetch(`${API_BASE}/api/run/nl`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nl_instructions: nlInstructions }),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(err.detail || "Run from NL failed");
  }
  return r.json();
}

export async function stopRun(): Promise<void> {
  await fetch(`${API_BASE}/api/run/stop`, { method: "POST" });
}

export async function getRunStatus(runId: string): Promise<{ run_id: string; status: string; testcase_id: string }> {
  const r = await fetch(`${API_BASE}/api/run_status/${runId}`);
  if (!r.ok) throw new Error("Run not found");
  return r.json();
}

export async function getRunLogs(runId: string): Promise<{ run_id: string; events: unknown[] }> {
  const r = await fetch(`${API_BASE}/api/run_logs/${runId}`);
  if (!r.ok) throw new Error("Run not found");
  return r.json();
}

export async function getRunScreenshots(runId: string): Promise<{ run_id: string; screenshots: { step: number; type: string; path: string }[] }> {
  const r = await fetch(`${API_BASE}/api/run_screenshots/${runId}`);
  if (!r.ok) throw new Error("Run not found");
  return r.json();
}

export async function getRunResult(runId: string): Promise<RunResult> {
  const r = await fetch(`${API_BASE}/api/run/${runId}/result`);
  if (!r.ok) throw new Error("Run not found");
  return r.json();
}

export function runStreamUrl(runId: string): string {
  return `${API_BASE}/api/run/${runId}/stream`;
}

// --- Metrics & Reports ---
export async function getGlobalMetrics(): Promise<GlobalMetrics> {
  const r = await fetch(`${API_BASE}/api/metrics/global`);
  if (!r.ok) throw new Error("Failed to load metrics");
  return r.json();
}

export async function getAgentMetrics(): Promise<AgentMetrics> {
  const r = await fetch(`${API_BASE}/api/metrics/agent`);
  if (!r.ok) throw new Error("Failed to load agent metrics");
  return r.json();
}

export async function getTestcaseMetrics(testcaseId: string): Promise<{ testcase_id: string; runs: number; passed: number; failed: number; pass_rate: number }> {
  const r = await fetch(`${API_BASE}/api/metrics/testcase/${testcaseId}`);
  if (!r.ok) throw new Error("Failed to load test case metrics");
  return r.json();
}

export async function getReportsRuns(limit = 100): Promise<{ runs: RunSummary[] }> {
  const r = await fetch(`${API_BASE}/api/reports/runs?limit=${limit}`);
  if (!r.ok) throw new Error("Failed to load runs");
  return r.json();
}

// --- Settings ---
export async function getSettings(): Promise<Settings> {
  const r = await fetch(`${API_BASE}/api/settings`);
  if (!r.ok) throw new Error("Failed to load settings");
  return r.json();
}

export async function saveSettings(settings: Settings): Promise<Settings> {
  const r = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!r.ok) throw new Error("Failed to save settings");
  return r.json();
}
