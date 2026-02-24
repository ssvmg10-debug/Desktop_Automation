import { useEffect, useState, useRef } from "react";
import { useParams } from "react-router-dom";
import { CheckCircle, XCircle, Square, FileCode, Image as ImageIcon, List } from "lucide-react";
import { getRunResult, getRunStatus, runStreamUrl, stopRun, screenshotUrl } from "../api";
import type { RunResult, RunStepResult } from "../api";

type Tab = "timeline" | "script" | "screenshots";

export default function LiveRun() {
  const { runId } = useParams<{ runId: string }>();
  const [status, setStatus] = useState<"idle" | "running" | "finished" | "error">("idle");
  const [result, setResult] = useState<RunResult | null>(null);
  const [steps, setSteps] = useState<RunStepResult[]>([]);
  const [script, setScript] = useState<string[]>([]);
  const [tab, setTab] = useState<Tab>("timeline");
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!runId) return;
    getRunStatus(runId).then((s) => setStatus(s.status === "passed" || s.status === "failed" ? "finished" : "running")).catch(() => setStatus("idle"));
    getRunResult(runId).then((r) => {
      setResult(r);
      setSteps(r.steps || []);
      setScript(r.script || []);
      setStatus("finished");
    }).catch(() => {});

    const es = new EventSource(runStreamUrl(runId));
    esRef.current = es;
    es.onmessage = (e) => {
      try {
        const ev = JSON.parse(e.data);
        if (ev.type === "step_done") {
          setSteps((prev) => [...prev, ev]);
          if (ev.script_lines) setScript(ev.script_lines);
          setStatus("running");
        } else if (ev.type === "finished") {
          setResult(ev.result);
          setSteps(ev.result?.steps || []);
          setScript(ev.result?.script || []);
          setStatus("finished");
          es.close();
        } else if (ev.type === "error" || ev.type === "stopped") {
          setStatus("error");
          es.close();
        }
      } catch (_) {}
    };
    es.onerror = () => {
      es.close();
      getRunResult(runId!).then((r) => { setResult(r); setSteps(r.steps || []); setScript(r.script || []); setStatus("finished"); }).catch(() => setStatus("error"));
    };
    return () => {
      es.close();
      esRef.current = null;
    };
  }, [runId]);

  const handleStop = () => {
    stopRun();
  };

  const statusIcon = (s: string) =>
    s === "passed" ? <CheckCircle size={16} className="text-green-500 shrink-0" /> : <XCircle size={16} className="text-red-500 shrink-0" />;

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Live Execution — {runId?.slice(0, 8)}</h1>
        {status === "running" && (
          <button type="button" onClick={handleStop} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-red-500 text-white font-medium hover:bg-red-600">
            <Square size={18} />
            Stop
          </button>
        )}
        {status === "running" && <span className="px-3 py-1 rounded bg-primary-100 text-primary-700 text-sm font-medium">Running…</span>}
        {status === "finished" && result && (
          <span className={`px-3 py-1 rounded text-sm font-medium ${result.status === "passed" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}>
            {result.status === "passed" ? "Passed" : "Failed"}
          </span>
        )}
      </div>

      <div className="flex gap-2 border-b border-slate-200 mb-4">
        {(["timeline", "script", "screenshots"] as Tab[]).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium rounded-t ${tab === t ? "bg-white border border-b-0 border-slate-200 text-primary-600" : "text-slate-500 hover:text-slate-700"}`}
          >
            {t === "timeline" && <List size={14} className="inline mr-1" />}
            {t === "script" && <FileCode size={14} className="inline mr-1" />}
            {t === "screenshots" && <ImageIcon size={14} className="inline mr-1" />}
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      {tab === "timeline" && (
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <ul className="space-y-2">
            {steps.map((r, i) => (
              <li key={i} className="flex gap-2 items-start text-sm">
                {statusIcon(r.status)}
                <span className="font-medium text-slate-800">[{r.index}] {r.step}</span>
                {r.confidence != null && <span className="text-slate-500">({(r.confidence * 100).toFixed(0)}%)</span>}
                {r.coords && <span className="text-slate-400 text-xs">@ {r.coords.join(", ")}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {tab === "script" && (
        <div className="bg-slate-900 text-slate-100 rounded-xl p-4 font-mono text-sm overflow-x-auto">
          {result?.automation_script
            ? result.automation_script.split("\n").map((line, i) => <div key={i}>{line || " "}</div>)
            : script.map((line, i) => <div key={i}>    {line}</div>)}
          {!result?.automation_script && script.length === 0 && <div className="text-slate-500">Script will appear as steps run.</div>}
        </div>
      )}

      {tab === "screenshots" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {steps.map((r, i) => (
            <div key={i} className="space-y-1">
              <span className="text-sm font-medium text-slate-600">Step {r.index}: {r.step}</span>
              <div className="flex gap-2 flex-wrap">
                {r.before && (
                  <div>
                    <p className="text-xs text-slate-400">Before</p>
                    <img src={screenshotUrl(r.before)} alt="" className="rounded border max-h-48 object-contain bg-slate-50" />
                  </div>
                )}
                {r.after && (
                  <div>
                    <p className="text-xs text-slate-400">After</p>
                    <img src={screenshotUrl(r.after)} alt="" className="rounded border max-h-48 object-contain bg-slate-50" />
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {result?.script_file && (
        <div className="mt-4">
          <a
            href={`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/results/${result.script_file.replace(/^.*[/\\]/, "")}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-primary-600 hover:underline"
          >
            Download generated script
          </a>
        </div>
      )}
    </div>
  );
}
