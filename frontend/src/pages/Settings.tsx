import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { getSettings, saveSettings, type Settings } from "../api";

export default function SettingsPage() {
  const [s, setS] = useState<Settings>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    getSettings().then(setS).catch(() => setS({}));
  }, []);

  const update = (key: keyof Settings, value: unknown) => {
    setS((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const next = await saveSettings(s);
      setS(next);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Settings</h1>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600 disabled:opacity-50"
        >
          <Save size={18} />
          Save
        </button>
      </div>

      <div className="max-w-xl space-y-6 bg-white rounded-xl border border-slate-200 p-6">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Platform</label>
          <select
            value={s.platform ?? "windows"}
            onChange={(e) => update("platform", e.target.value)}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          >
            <option value="windows">Windows</option>
            <option value="mac">macOS</option>
            <option value="linux">Linux</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Confidence threshold</label>
          <input
            type="number"
            min="0"
            max="1"
            step="0.05"
            value={s.confidence_threshold ?? 0.85}
            onChange={(e) => update("confidence_threshold", parseFloat(e.target.value))}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Fuzzy threshold</label>
          <input
            type="number"
            min="0"
            max="1"
            step="0.05"
            value={s.fuzzy_threshold ?? 0.75}
            onChange={(e) => update("fuzzy_threshold", parseFloat(e.target.value))}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Max retries</label>
          <input
            type="number"
            min="0"
            max="10"
            value={s.max_retries ?? 3}
            onChange={(e) => update("max_retries", parseInt(e.target.value, 10))}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Healing level</label>
          <select
            value={s.healing_level ?? "medium"}
            onChange={(e) => update("healing_level", e.target.value)}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          >
            <option value="basic">Basic</option>
            <option value="medium">Medium</option>
            <option value="aggressive">Aggressive</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Log verbosity</label>
          <select
            value={s.log_verbosity ?? "info"}
            onChange={(e) => update("log_verbosity", e.target.value)}
            className="rounded border border-slate-200 px-3 py-2 w-full"
          >
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="video"
            checked={s.video_recording ?? false}
            onChange={(e) => update("video_recording", e.target.checked)}
            className="rounded border-slate-300"
          />
          <label htmlFor="video" className="text-sm text-slate-700">Video recording</label>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Desktop app path (optional)</label>
          <input
            type="text"
            placeholder="C:\Program Files\MyApp\app.exe"
            value={s.desktop_app_path ?? ""}
            onChange={(e) => update("desktop_app_path", e.target.value || null)}
            className="rounded border border-slate-200 px-3 py-2 w-full font-mono text-sm"
          />
        </div>
        <div className="border-t border-slate-200 pt-4 mt-4">
          <h3 className="font-medium text-slate-800 mb-2">Vision / Automation backends</h3>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">SikuliX JAR path (sikulixapi or sikulixide)</label>
            <input
              type="text"
              placeholder="C:\Users\parav\Downloads\sikulixapi-2.0.5-win.jar"
              value={s.sikulix_jar_path ?? ""}
              onChange={(e) => update("sikulix_jar_path", e.target.value || null)}
              className="rounded border border-slate-200 px-3 py-2 w-full font-mono text-sm"
            />
          </div>
          <div className="flex flex-wrap gap-4 mt-3">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={s.use_airtest ?? true} onChange={(e) => update("use_airtest", e.target.checked)} className="rounded border-slate-300" />
              <span className="text-sm text-slate-700">Use Airtest</span>
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={s.use_sikulix ?? true} onChange={(e) => update("use_sikulix", e.target.checked)} className="rounded border-slate-300" />
              <span className="text-sm text-slate-700">Use SikuliX</span>
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={s.use_flaui ?? true} onChange={(e) => update("use_flaui", e.target.checked)} className="rounded border-slate-300" />
              <span className="text-sm text-slate-700">Use FlaUI (Windows)</span>
            </label>
          </div>
        </div>
      </div>
    </div>
  );
}
