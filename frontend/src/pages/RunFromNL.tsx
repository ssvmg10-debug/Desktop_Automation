import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Play, Sparkles, Loader2 } from "lucide-react";
import { planFromNL, runFromNL, type Step } from "../api";

const DEFAULT_NL = `Go to ginger by Amdocs application
Click on solution selection dropdown beside please load solution
click on create new solution
Enter solution name as Test3
Browse the solution folder to Desktop
Click on select application
Enter name as test3
select web as platform
Click on ok
Enter Solution Passwords Encryption Key as Test@12345`;

export default function RunFromNL() {
  const navigate = useNavigate();
  const [nl, setNl] = useState(DEFAULT_NL);
  const [steps, setSteps] = useState<Step[] | null>(null);
  const [planning, setPlanning] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handlePlan = async () => {
    setError(null);
    setPlanning(true);
    try {
      const res = await planFromNL(nl);
      setSteps(res.steps || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Plan failed");
      setSteps(null);
    } finally {
      setPlanning(false);
    }
  };

  const handleRun = async () => {
    setError(null);
    setRunning(true);
    try {
      const res = await runFromNL(nl);
      navigate(`/run/${res.run_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Run failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl">
      <h1 className="text-2xl font-bold text-slate-800 mb-2">Run from natural language</h1>
      <p className="text-slate-600 text-sm mb-6">
        Describe your test in plain English. The LLM will convert it to steps, then you can run the test.
      </p>

      <div className="mb-4">
        <label className="block text-sm font-medium text-slate-700 mb-2">Natural language instructions</label>
        <textarea
          value={nl}
          onChange={(e) => setNl(e.target.value)}
          rows={12}
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          placeholder="e.g. Go to Ginger. Click solution dropdown. Click Create new solution. Enter solution name as Test3..."
        />
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="flex gap-3 mb-6">
        <button
          type="button"
          onClick={handlePlan}
          disabled={planning || !nl.trim()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-600 text-white font-medium hover:bg-slate-500 disabled:opacity-50"
        >
          {planning ? <Loader2 size={18} className="animate-spin" /> : <Sparkles size={18} />}
          Plan (LLM)
        </button>
        <button
          type="button"
          onClick={handleRun}
          disabled={running || !nl.trim()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600 disabled:opacity-50"
        >
          {running ? <Loader2 size={18} className="animate-spin" /> : <Play size={18} />}
          Run test
        </button>
      </div>

      {steps != null && steps.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
          <h2 className="px-4 py-3 font-semibold text-slate-800 border-b border-slate-100">
            Planned steps ({steps.length})
          </h2>
          <ul className="divide-y divide-slate-100">
            {steps.map((s, i) => (
              <li key={i} className="px-4 py-3 flex flex-wrap gap-x-4 gap-y-1 text-sm">
                <span className="font-medium text-slate-700">{i + 1}. {s.name}</span>
                <span className="text-slate-500">action: {s.action}</span>
                {s.ocr_text && <span className="text-slate-500">ocr: &quot;{s.ocr_text}&quot;</span>}
                {s.text && <span className="text-slate-500">text: &quot;{s.text}&quot;</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
