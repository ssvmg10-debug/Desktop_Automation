import { useState } from "react";
import { GripVertical, Trash2, Plus, Image as ImageIcon } from "lucide-react";
import type { TestCase, Step } from "../api";
import { templateImageUrl } from "../api";

type Props = {
  testCase: TestCase | null;
  onStepsChange: (steps: Step[]) => void;
  templates: { name: string; path: string }[];
};

export default function CenterPanel({ testCase, onStepsChange, templates }: Props) {
  const [editingIndex, setEditingIndex] = useState<number | null>(null);

  if (!testCase) {
    return (
      <div className="flex-1 flex items-center justify-center bg-white border-r border-slate-200 text-slate-500">
        <p>Select a test case or add a new one</p>
      </div>
    );
  }

  const steps = testCase.steps || [];

  const updateStep = (index: number, updates: Partial<Step>) => {
    const next = steps.map((s, i) => (i === index ? { ...s, ...updates } : s));
    onStepsChange(next);
  };

  const removeStep = (index: number) => {
    onStepsChange(steps.filter((_, i) => i !== index));
    setEditingIndex(null);
  };

  const addStep = () => {
    onStepsChange([...steps, { name: "New Step", action: "click", template: "" }]);
    setEditingIndex(steps.length);
  };

  return (
    <div className="flex-1 flex flex-col bg-white border-r border-slate-200 min-w-0">
      <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
        <h2 className="font-semibold text-slate-800">{testCase.name || testCase.id}</h2>
        <span className="text-sm text-slate-500">{steps.length} steps</span>
      </div>
      <div className="flex-1 overflow-y-auto p-4 scrollbar-thin">
        <div className="space-y-3">
          {steps.map((step, index) => (
            <div
              key={index}
              className="rounded-lg border border-slate-200 bg-slate-50/50 overflow-hidden"
            >
              <div className="flex items-center gap-2 px-3 py-2 bg-white border-b border-slate-100">
                <GripVertical size={16} className="text-slate-400 cursor-grab" />
                <span className="text-slate-600 font-medium">Step {index + 1}</span>
                <button
                  type="button"
                  onClick={() => removeStep(index)}
                  className="ml-auto p-1 rounded hover:bg-red-100 text-slate-400 hover:text-red-600"
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <div className="p-3 space-y-2">
                <div className="flex gap-2">
                  <label className="w-24 text-xs text-slate-500 shrink-0">Name</label>
                  <input
                    type="text"
                    value={step.name}
                    onChange={(e) => updateStep(index, { name: e.target.value })}
                    className="flex-1 rounded border border-slate-200 px-2 py-1 text-sm"
                    placeholder="Step name"
                  />
                </div>
                <div className="flex gap-2">
                  <label className="w-24 text-xs text-slate-500 shrink-0">Template</label>
                  <div className="flex-1 flex gap-2 items-center">
                    <select
                      value={step.template || ""}
                      onChange={(e) => updateStep(index, { template: e.target.value || undefined })}
                      className="rounded border border-slate-200 px-2 py-1 text-sm flex-1"
                    >
                      <option value="">— Select —</option>
                      {templates.map((t) => (
                        <option key={t.name} value={t.name}>
                          {t.name}
                        </option>
                      ))}
                    </select>
                    {step.template && (
                      <img
                        src={templateImageUrl(step.template)}
                        alt=""
                        className="w-12 h-12 object-contain rounded border border-slate-200 bg-white"
                        onError={(e) => (e.currentTarget.style.display = "none")}
                      />
                    )}
                  </div>
                </div>
                <div className="flex gap-2">
                  <label className="w-24 text-xs text-slate-500 shrink-0">Action</label>
                  <select
                    value={step.action}
                    onChange={(e) => updateStep(index, { action: e.target.value })}
                    className="rounded border border-slate-200 px-2 py-1 text-sm"
                  >
                    <option value="click">Click</option>
                    <option value="type">Type</option>
                  </select>
                </div>
                {step.action === "type" && (
                  <div className="flex gap-2">
                    <label className="w-24 text-xs text-slate-500 shrink-0">Text</label>
                    <input
                      type="text"
                      value={step.text || ""}
                      onChange={(e) => updateStep(index, { text: e.target.value })}
                      className="flex-1 rounded border border-slate-200 px-2 py-1 text-sm"
                      placeholder="Text to type"
                    />
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
        <button
          type="button"
          onClick={addStep}
          className="mt-3 flex items-center gap-2 px-3 py-2 rounded-lg border border-dashed border-slate-300 text-slate-500 hover:border-primary-400 hover:text-primary-600 text-sm"
        >
          <Plus size={16} />
          Add step
        </button>
      </div>
    </div>
  );
}
