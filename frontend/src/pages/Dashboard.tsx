import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Play, CheckCircle, XCircle, Activity, TrendingUp } from "lucide-react";
import { getGlobalMetrics, getReportsRuns, type GlobalMetrics, type RunSummary } from "../api";

export default function Dashboard() {
  const [metrics, setMetrics] = useState<GlobalMetrics | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);

  useEffect(() => {
    getGlobalMetrics().then(setMetrics).catch(() => setMetrics(null));
    getReportsRuns(10).then((d) => setRuns(d.runs || [])).catch(() => setRuns([]));
  }, []);

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Dashboard</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <Card
          title="Total Runs"
          value={metrics?.total_runs ?? 0}
          icon={<Activity size={24} />}
          className="bg-white border border-slate-200"
        />
        <Card
          title="Passed"
          value={metrics?.passed ?? 0}
          sub={`${(metrics?.pass_rate ?? 0).toFixed(1)}%`}
          icon={<CheckCircle size={24} className="text-green-500" />}
          className="bg-white border border-slate-200"
        />
        <Card
          title="Failed"
          value={metrics?.failed ?? 0}
          icon={<XCircle size={24} className="text-red-500" />}
          className="bg-white border border-slate-200"
        />
        <Card
          title="Avg Confidence"
          value={metrics?.avg_confidence != null ? `${(metrics.avg_confidence * 100).toFixed(1)}%` : "—"}
          icon={<TrendingUp size={24} className="text-primary-500" />}
          className="bg-white border border-slate-200"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3">Quick stats</h2>
          <ul className="space-y-2 text-sm">
            <li className="flex justify-between">
              <span className="text-slate-600">Healing rate</span>
              <span>{metrics?.total_runs ? ((metrics.healed_count / metrics.total_runs) * 100).toFixed(1) : 0}%</span>
            </li>
            <li className="flex justify-between">
              <span className="text-slate-600">Avg execution time</span>
              <span>{(metrics?.avg_duration_sec ?? 0).toFixed(1)}s</span>
            </li>
          </ul>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3">Recent runs</h2>
          <ul className="space-y-2">
            {runs.length === 0 && <li className="text-slate-500 text-sm">No runs yet. Run a test from Test Cases.</li>}
            {runs.slice(0, 5).map((r) => (
              <li key={r.run_id} className="flex items-center justify-between text-sm">
                <Link to={`/run/${r.run_id}`} className="text-primary-600 hover:underline truncate flex-1">
                  {r.testcase_id}
                </Link>
                <span className={`shrink-0 ml-2 px-2 py-0.5 rounded text-xs ${r.status === "passed" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}>
                  {r.status}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-6">
        <Link
          to="/tests"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600"
        >
          <Play size={18} />
          Go to Test Cases
        </Link>
      </div>
    </div>
  );
}

function Card({
  title,
  value,
  sub,
  icon,
  className = "",
}: {
  title: string;
  value: number | string;
  sub?: string;
  icon: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`rounded-xl p-4 flex items-start justify-between ${className}`}>
      <div>
        <p className="text-sm text-slate-500">{title}</p>
        <p className="text-2xl font-bold text-slate-800 mt-1">{value}</p>
        {sub != null && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
      </div>
      <div className="text-slate-400">{icon}</div>
    </div>
  );
}
