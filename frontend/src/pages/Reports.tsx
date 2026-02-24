import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClipboardList, Download } from "lucide-react";
import { getReportsRuns, type RunSummary } from "../api";

export default function Reports() {
  const [runs, setRuns] = useState<RunSummary[]>([]);

  useEffect(() => {
    getReportsRuns(100).then((d) => setRuns(d.runs || [])).catch(() => setRuns([]));
  }, []);

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Reports & Artifacts</h1>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-50 border-b border-slate-200">
            <tr>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Run ID</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Test Case</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Status</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Steps</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Duration</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Confidence</th>
              <th className="w-24" />
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 && (
              <tr>
                <td colSpan={7} className="py-8 text-center text-slate-500">
                  No runs yet. Execute a test from Test Cases to see reports here.
                </td>
              </tr>
            )}
            {runs.map((r) => (
              <tr key={r.run_id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="py-3 px-4 font-mono text-sm text-slate-600">{r.run_id?.slice(0, 8)}…</td>
                <td className="py-3 px-4">{r.testcase_id}</td>
                <td className="py-3 px-4">
                  <span className={`px-2 py-0.5 rounded text-xs font-medium ${r.status === "passed" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}>
                    {r.status}
                  </span>
                </td>
                <td className="py-3 px-4 text-slate-600">{r.passed_steps ?? r.steps_count ?? "—"} / {r.steps_count ?? "—"}</td>
                <td className="py-3 px-4 text-slate-600">{(r.duration_sec ?? 0).toFixed(1)}s</td>
                <td className="py-3 px-4 text-slate-600">{r.avg_confidence != null ? `${(r.avg_confidence * 100).toFixed(0)}%` : "—"}</td>
                <td className="py-3 px-4">
                  <Link to={`/run/${r.run_id}`} className="text-primary-600 hover:underline text-sm flex items-center gap-1">
                    <Download size={14} />
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
