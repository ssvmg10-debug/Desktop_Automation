import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Layout from "./layout/Layout";
import Dashboard from "./pages/Dashboard";
import Tests from "./pages/Tests";
import TestDesigner from "./pages/TestDesigner";
import Templates from "./pages/Templates";
import LiveRun from "./pages/LiveRun";
import RunFromNL from "./pages/RunFromNL";
import Reports from "./pages/Reports";
import Metrics from "./pages/Metrics";
import SettingsPage from "./pages/Settings";
import "./index.css";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="tests" element={<Tests />} />
          <Route path="tests/:id" element={<TestDesigner />} />
          <Route path="templates" element={<Templates />} />
          <Route path="run/:runId" element={<LiveRun />} />
          <Route path="run-nl" element={<RunFromNL />} />
          <Route path="reports" element={<Reports />} />
          <Route path="metrics" element={<Metrics />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
