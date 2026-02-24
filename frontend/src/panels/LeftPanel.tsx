import { useRef } from "react";
import { FileText, Image, Plus, RefreshCw, Upload } from "lucide-react";
import type { TestCaseSummary } from "../api";

type Props = {
  testCases: TestCaseSummary[];
  templates: { name: string; path: string }[];
  selectedTestId: string | null;
  onSelectTest: (id: string) => void;
  onAddTest: () => void;
  onUploadTemplate: (file: File) => Promise<void>;
  onRefresh: () => void;
};

export default function LeftPanel({
  testCases,
  templates,
  selectedTestId,
  onSelectTest,
  onAddTest,
  onUploadTemplate,
  onRefresh,
}: Props) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onUploadTemplate(file);
    e.target.value = "";
  };

  return (
    <div className="w-64 shrink-0 bg-slate-800 text-slate-200 flex flex-col border-r border-slate-700">
      <div className="p-3 border-b border-slate-700">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold uppercase text-slate-400">Test Cases</span>
          <div className="flex gap-1">
            <button
              type="button"
              onClick={onRefresh}
              className="p-1 rounded hover:bg-slate-700 text-slate-400 hover:text-white"
              title="Refresh"
            >
              <RefreshCw size={14} />
            </button>
            <button
              type="button"
              onClick={onAddTest}
              className="p-1 rounded hover:bg-slate-700 text-primary-400 hover:text-primary-300"
              title="Add test case"
            >
              <Plus size={14} />
            </button>
          </div>
        </div>
        <ul className="space-y-0.5 max-h-48 overflow-y-auto scrollbar-thin">
          {testCases.map((tc) => (
            <li key={tc.id}>
              <button
                type="button"
                onClick={() => onSelectTest(tc.id)}
                className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-left text-sm ${
                  selectedTestId === tc.id ? "bg-primary-600 text-white" : "hover:bg-slate-700"
                }`}
              >
                <FileText size={14} className="shrink-0" />
                <span className="truncate">{tc.name || tc.id}</span>
                <span className="ml-auto text-xs text-slate-500">{tc.steps_count}</span>
              </button>
            </li>
          ))}
        </ul>
      </div>

      <div className="p-3 flex-1 flex flex-col min-h-0">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold uppercase text-slate-400">Templates</span>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={handleFileChange}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="p-1 rounded hover:bg-slate-700 text-primary-400 hover:text-primary-300"
            title="Upload template"
          >
            <Upload size={14} />
          </button>
        </div>
        <ul className="space-y-0.5 overflow-y-auto scrollbar-thin flex-1">
          {templates.map((t) => (
            <li key={t.name} className="flex items-center gap-2 px-2 py-1 rounded hover:bg-slate-700 text-sm">
              <Image size={14} className="shrink-0 text-slate-500" />
              <span className="truncate">{t.name}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
