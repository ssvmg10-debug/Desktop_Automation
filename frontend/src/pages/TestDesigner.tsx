import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Save, Play, GripVertical, Trash2, Plus } from "lucide-react";
import { getTestCase, saveTestCase, listTemplates, startRun, type TestCase, type Step } from "../api";
import { templateImageUrl } from "../api";

export default function TestDesigner() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [tc, setTc] = useState<TestCase | null>(null);
  const [templates, setTemplates] = useState<{ name: string }[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!id) return;
    getTestCase(id).then(setTc).catch(() => setTc(null));
    listTemplates().then(setTemplates).catch(() => setTemplates([]));
  }, [id]);

  const updateStep = useCallback((index: number, updates: Partial<Step>) => {
    setTc((prev) => {
      if (!prev) return prev;
      const steps = prev.steps.map((s, i) => (i === index ? { ...s, ...updates } : s));
      return { ...prev, steps };
    });
  }, []);

  const removeStep = useCallback((index: number) => {
    setTc((prev) => {
      if (!prev) return prev;
      return { ...prev, steps: prev.steps.filter((_, i) => i !== index) };
    });
  }, []);

  const addStep = useCallback(() => {
    setTc((prev) => {
      if (!prev) return prev;
      return { ...prev, steps: [...prev.steps, { name: "New step", action: "click", template: "" }] };
    });
  }, []);

  const moveStep = useCallback((from: number, to: number) => {
    setTc((prev) => {
      if (!prev || to < 0 || to >= prev.steps.length) return prev;
      const steps = [...prev.steps];
      const [item] = steps.splice(from, 1);
      steps.splice(to, 0, item);
      return { ...prev, steps };
    });
  }, []);

  const handleSave = async () => {
    if (!tc || !id) return;
    setSaving(true);
    try {
      await saveTestCase(id, tc);
    } finally {
      setSaving(false);
    }
  };

  const handleRun = async () => {
    if (!tc) return;
    try {
      const { run_id } = await startRun(tc.id, tc);
      navigate(`/run/${run_id}`);
    } catch (e) {
      console.error(e);
    }
  };

  if (!tc) return <div className="p-6 text-slate-500">Loading…</div>;

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Test Case Designer — {tc.name || tc.id}</h1>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-600 text-white font-medium hover:bg-slate-500 disabled:opacity-50"
          >
            <Save size={18} />
            Save
          </button>
          <button
            type="button"
            onClick={handleRun}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600"
          >
            <Play size={18} />
            Run test
          </button>
        </div>
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-slate-600 mb-1">Test case name</label>
        <input
          type="text"
          value={tc.name || ""}
          onChange={(e) => setTc((p) => (p ? { ...p, name: e.target.value } : p))}
          className="rounded border border-slate-200 px-3 py-2 w-full max-w-md"
        />
      </div>

      <div className="space-y-3">
        {tc.steps.map((step, index) => (
          <div
            key={index}
            className="rounded-lg border border-slate-200 bg-white overflow-hidden"
          >
            <div className="flex items-center gap-2 px-3 py-2 bg-slate-50 border-b border-slate-100">
              <GripVertical size={16} className="text-slate-400 cursor-grab" />
              <span className="font-medium text-slate-700">Step {index + 1}</span>
              <div className="flex gap-1 ml-2">
                <button type="button" onClick={() => moveStep(index, index - 1)} className="text-xs text-slate-500 hover:text-slate-700">↑</button>
                <button type="button" onClick={() => moveStep(index, index + 1)} className="text-xs text-slate-500 hover:text-slate-700">↓</button>
              </div>
              <button type="button" onClick={() => removeStep(index)} className="ml-auto p-1 rounded hover:bg-red-100 text-slate-400 hover:text-red-600">
                <Trash2 size={14} />
              </button>
            </div>
            <div className="p-3 grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-slate-500 mb-1">Name</label>
                <input
                  type="text"
                  value={step.name}
                  onChange={(e) => updateStep(index, { name: e.target.value })}
                  className="rounded border border-slate-200 px-2 py-1.5 w-full text-sm"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Template</label>
                <div className="flex gap-2 items-center">
                  <select
                    value={step.template || ""}
                    onChange={(e) => updateStep(index, { template: e.target.value || undefined })}
                    className="rounded border border-slate-200 px-2 py-1.5 text-sm flex-1"
                  >
                    <option value="">— Select —</option>
                    {templates.map((t) => (
                      <option key={t.name} value={t.name}>{t.name}</option>
                    ))}
                  </select>
                  {step.template && (
                    <img src={templateImageUrl(step.template)} alt="" className="w-10 h-10 object-contain rounded border bg-white" onError={(e) => (e.currentTarget.style.display = "none")} />
                  )}
                </div>
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Action</label>
                <select
                  value={step.action}
                  onChange={(e) => updateStep(index, { action: e.target.value })}
                  className="rounded border border-slate-200 px-2 py-1.5 text-sm"
                >
                  <option value="click">Click</option>
                  <option value="type">Type</option>
                </select>
              </div>
              {step.action === "type" && (
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Text</label>
                  <input
                    type="text"
                    value={step.text || ""}
                    onChange={(e) => updateStep(index, { text: e.target.value })}
                    className="rounded border border-slate-200 px-2 py-1.5 w-full text-sm"
                  />
                </div>
              )}
            </div>
          </div>
        ))}
        <button
          type="button"
          onClick={addStep}
          className="flex items-center gap-2 px-3 py-2 rounded-lg border border-dashed border-slate-300 text-slate-500 hover:border-primary-400 hover:text-primary-600 text-sm"
        >
          <Plus size={16} />
          Add step
        </button>
      </div>
    </div>
  );
}
