import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus } from "lucide-react";
import { listTestCases, createTestCase, type TestCaseSummary } from "../api";

export default function Tests() {
  const navigate = useNavigate();
  const [list, setList] = useState<TestCaseSummary[]>([]);

  useEffect(() => {
    listTestCases().then(setList).catch(() => setList([]));
  }, []);

  const handleNew = async () => {
    try {
      const tc = await createTestCase({ id: "TC_new", name: "New Test Case", steps: [] });
      setList((prev) => [...prev, { id: tc.id, name: tc.name, filename: tc.id + ".json", steps_count: 0 }]);
      navigate(`/tests/${tc.id}`);
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">Test Cases</h1>
        <button
          type="button"
          onClick={handleNew}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-500 text-white font-medium hover:bg-primary-600"
        >
          <Plus size={18} />
          Add test case
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-50 border-b border-slate-200">
            <tr>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Name</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">ID</th>
              <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">Steps</th>
              <th className="w-20" />
            </tr>
          </thead>
          <tbody>
            {list.length === 0 && (
              <tr>
                <td colSpan={4} className="py-8 text-center text-slate-500">
                  No test cases. Click "Add test case" to create one.
                </td>
              </tr>
            )}
            {list.map((tc) => (
              <tr key={tc.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="py-3 px-4">
                  <Link to={`/tests/${tc.id}`} className="font-medium text-primary-600 hover:underline">
                    {tc.name || tc.id}
                  </Link>
                </td>
                <td className="py-3 px-4 text-slate-600 text-sm">{tc.id}</td>
                <td className="py-3 px-4 text-slate-600">{tc.steps_count}</td>
                <td className="py-3 px-4">
                  <Link
                    to={`/tests/${tc.id}`}
                    className="text-sm text-primary-600 hover:underline"
                  >
                    Edit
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
