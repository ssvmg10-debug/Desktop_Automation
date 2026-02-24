import { Play, Square, Save, FileCode } from "lucide-react";
import type { RunState } from "../App";
import type { TestCase } from "../api";

type Props = {
  runState: RunState;
  onRun: () => void;
  onStop: () => void;
  onSave: () => void;
  testCase: TestCase | null;
  selectedTestId: string | null;
};

export default function BottomBar({ runState, onRun, onStop, onSave, testCase, selectedTestId }: Props) {
  const running = runState === "running";

  return (
    <div className="shrink-0 flex items-center gap-3 px-4 py-2 bg-slate-800 text-white border-t border-slate-700">
      <button
        type="button"
        onClick={onRun}
        disabled={running || !testCase}
        className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed font-medium text-sm"
      >
        <Play size={16} />
        Run test
      </button>
      <button
        type="button"
        onClick={onStop}
        disabled={!running}
        className="flex items-center gap-2 px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium text-sm"
      >
        <Square size={16} />
        Stop
      </button>
      <button
        type="button"
        onClick={onSave}
        disabled={!testCase || !selectedTestId}
        className="flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-600 hover:bg-slate-500 disabled:opacity-50 font-medium text-sm"
      >
        <Save size={16} />
        Save
      </button>
      <span className="text-slate-400 text-sm ml-2">
        {testCase ? `${testCase.steps?.length ?? 0} steps` : "No test case"}
      </span>
    </div>
  );
}
