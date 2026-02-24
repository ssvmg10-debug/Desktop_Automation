import { useEffect, useState } from "react";
import { BarChart3, Eye, Heart, Monitor } from "lucide-react";
import { getGlobalMetrics, getAgentMetrics, type GlobalMetrics, type AgentMetrics } from "../api";

export default function Metrics() {
  const [global, setGlobal] = useState<GlobalMetrics | null>(null);
  const [agent, setAgent] = useState<AgentMetrics | null>(null);

  useEffect(() => {
    getGlobalMetrics().then(setGlobal).catch(() => setGlobal(null));
    getAgentMetrics().then(setAgent).catch(() => setAgent(null));
  }, []);

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Agent Metrics Dashboard</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
            <BarChart3 size={18} />
            Global metrics
          </h2>
          <ul className="space-y-2 text-sm">
            <li className="flex justify-between"><span className="text-slate-600">Total runs</span><span className="font-medium">{global?.total_runs ?? 0}</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Pass rate</span><span className="font-medium">{(global?.pass_rate ?? 0).toFixed(1)}%</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Avg duration</span><span className="font-medium">{(global?.avg_duration_sec ?? 0).toFixed(1)}s</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Avg confidence</span><span className="font-medium">{global?.avg_confidence != null ? `${(global.avg_confidence * 100).toFixed(1)}%` : "—"}</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Healed count</span><span className="font-medium">{global?.healed_count ?? 0}</span></li>
          </ul>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
            <Eye size={18} />
            VisionAgent
          </h2>
          <ul className="space-y-2 text-sm">
            <li className="flex justify-between"><span className="text-slate-600">Avg confidence</span><span className="font-medium">{agent?.vision?.avg_confidence != null ? `${(agent.vision.avg_confidence * 100).toFixed(1)}%` : "—"}</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Sample count</span><span className="font-medium">{agent?.vision?.sample_count ?? 0}</span></li>
          </ul>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
            <Heart size={18} />
            HealingAgent
          </h2>
          <ul className="space-y-2 text-sm">
            <li className="flex justify-between"><span className="text-slate-600">Healed count</span><span className="font-medium">{agent?.healing?.healed_count ?? 0}</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Healing rate</span><span className="font-medium">{(agent?.healing?.rate ?? 0).toFixed(1)}%</span></li>
            <li className="flex justify-between"><span className="text-slate-600">Total samples</span><span className="font-medium">{agent?.healing?.total ?? 0}</span></li>
          </ul>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
            <Monitor size={18} />
            DesktopAgent
          </h2>
          <ul className="space-y-2 text-sm">
            <li className="flex justify-between"><span className="text-slate-600">Sample count</span><span className="font-medium">{agent?.desktop?.sample_count ?? 0}</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}
