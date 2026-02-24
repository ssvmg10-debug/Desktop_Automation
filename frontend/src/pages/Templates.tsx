import { useEffect, useState, useRef } from "react";
import { Upload, Image as ImageIcon } from "lucide-react";
import { listTemplates, uploadTemplate, templateImageUrl, type TemplateInfo } from "../api";

export default function Templates() {
  const [templates, setTemplates] = useState<TemplateInfo[]>([]);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    listTemplates().then(setTemplates).catch(() => setTemplates([]));
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await uploadTemplate(file);
      const list = await listTemplates();
      setTemplates(list);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Template Library</h1>
        <div>
          <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={handleUpload} />
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600 disabled:opacity-50"
          >
            <Upload size={18} />
            {uploading ? "Uploading…" : "Upload template"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {templates.length === 0 && (
          <p className="col-span-full text-slate-500">No templates. Upload PNG/JPG images to use as UI targets.</p>
        )}
        {templates.map((t) => (
          <div key={t.name} className="rounded-xl border border-slate-200 bg-white overflow-hidden shadow-sm">
            <div className="aspect-video bg-slate-100 flex items-center justify-center p-2">
              <img
                src={templateImageUrl(t.name)}
                alt={t.name}
                className="max-w-full max-h-full object-contain"
                onError={(e) => (e.currentTarget.style.display = "none")}
              />
            </div>
            <div className="p-2 flex items-center gap-2">
              <ImageIcon size={14} className="text-slate-400 shrink-0" />
              <span className="text-sm font-medium text-slate-700 truncate" title={t.name}>{t.name}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
