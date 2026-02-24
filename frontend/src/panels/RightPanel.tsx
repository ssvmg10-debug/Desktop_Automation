import { useState } from "react";
import { CheckCircle, XCircle, Clock, FileCode, Image as ImageIcon, List } from "lucide-react";
import { screenshotUrl } from "../api";
import type { RunState } from "../App";
import type { RunStepResult, RunResult } from "../api";

type Props = {
  runState: RunState;
  stepResults: RunStepResult[];
  scriptLines: string[];
  finalResult: RunResult | null;
  screenshots: { before?: string; after?: string }[];
};

const statusIcon = (status: string) => {
  if (status === "passed") return <CheckCircle size={16} className="text-green-500 shrink-0" />;
  if (status === "failed") return <XCircle size={16} className="text-red-500 shrink-0" />;
  return <Clock size={16} className="text-amber-500 shrink-0" />;
};

export default function RightPanel({
  runState,
  stepResults,
  scriptLines,
  finalResult,
  screenshots,
}: Props) {
  const [tab, setTab] = useState<"timeline" | "script" | "screenshots">("timeline");

  return (
    <div className="w-96 shrink-0 flex flex-col bg-white border-l border-slate-200">
      <div className="px-3 py-2 border-b border-slate-200 flex items-center gap-1">
        <span className="text-xs font-semibold uppercase text-slate-500">Execution Output</span>
        {runState === "running" && (
          <span className="ml-2 px-2 py-0.5 rounded bg-primary-100 text-primary-700 text-xs font-medium">
            Running…
          </span>
        )}
        {runState === "finished" && finalResult && (
          <span
            className={`ml-2 px-2 py-0.5 rounded text-xs font-medium ${
              finalResult.status === "passed" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
            }`}
          >
            {finalResult.status === "passed" ? "Passed" : "Failed"}
          </span>
        )}
      </div>

      <div className="flex border-b border-slate-100">
        {(["timeline", "script", "screenshots"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-3 py-2 text-sm font-medium ${
              tab === t ? "text-primary-600 border-b-2 border-primary-500" : "text-slate-500 hover:text-slate-700"
            }`}
          >
            {t === "timeline" && <List size={14} className="inline mr-1" />}
            {t === "script" && <FileCode size={14} className="inline mr-1" />}
            {t === "screenshots" && <ImageIcon size={14} className="inline mr-1" />}
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-3 scrollbar-thin">
        {tab === "timeline" && (
          <ul className="space-y-2">
            {stepResults.length === 0 && runState === "idle" && (
              <li className="text-slate-500 text-sm">Run a test to see the timeline</li>
            )}
            {stepResults.map((r, i) => (
              <li key={i} className="flex gap-2 items-start text-sm">
                {statusIcon(r.status)}
                <div className="min-w-0">
                  <span className="font-medium text-slate-800">[{r.index}] {r.step}</span>
                  {r.confidence != null && (
                    <span className="ml-1 text-slate-500">({(r.confidence * 100).toFixed(0)}%)</span>
                  )}
                  {r.coords && (
                    <span className="ml-1 text-slate-400 text-xs">@ {r.coords.join(", ")}</span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}

        {tab === "script" && (
          <div className="font-mono text-xs bg-slate-900 text-slate-100 rounded-lg p-3 overflow-x-auto">
            {scriptLines.length === 0 && !finalResult?.automation_script && (
              <p className="text-slate-500">Generated script will appear here after run</p>
            )}
            {(finalResult?.automation_script
              ? finalResult.automation_script.split("\n")
              : scriptLines.map((l) => "    " + l)
            ).map((line, i) => (
              <div key={i} className="leading-relaxed">
                {line || " "}
              </div>
            ))}
          </div>
        )}

        {tab === "screenshots" && (
          <div className="space-y-3">
            {screenshots.filter((s) => s.before || s.after).length === 0 && (
              <p className="text-slate-500 text-sm">Screenshots will appear after run</p>
            )}
            {screenshots.map((s, i) => (
              <div key={i} className="space-y-1">
                <span className="text-xs font-medium text-slate-600">Step {i + 1}</span>
                <div className="flex gap-2 flex-wrap">
                  {s.before && (
                    <div>
                      <p className="text-xs text-slate-400 mb-0.5">Before</p>
                      <img
                        src={screenshotUrl(s.before)}
                        alt={`Step ${i + 1} before`}
                        className="rounded border border-slate-200 max-h-40 object-contain bg-slate-50"
                      />
                    </div>
                  )}
                  {s.after && (
                    <div>
                      <p className="text-xs text-slate-400 mb-0.5">After</p>
                      <img
                        src={screenshotUrl(s.after)}
                        alt={`Step ${i + 1} after`}
                        className="rounded border border-slate-200 max-h-40 object-contain bg-slate-50"
                      />
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {finalResult?.script_file && (
        <div className="p-3 border-t border-slate-200">
          <a
            href={`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/results/${finalResult.script_file.replace(/^.*[/\\]/, "")}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-primary-600 hover:underline"
          >
            Download generated script
          </a>
        </div>
      )}
    </div>
  );
}
