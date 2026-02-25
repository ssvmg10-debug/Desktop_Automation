import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  FileText,
  Image,
  Play,
  MessageSquare,
  ClipboardList,
  BarChart3,
  Settings,
} from "lucide-react";

const nav = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/tests", icon: FileText, label: "Test Cases" },
  { to: "/run-nl", icon: MessageSquare, label: "Run from NL" },
  { to: "/templates", icon: Image, label: "Templates" },
  { to: "/reports", icon: ClipboardList, label: "Reports" },
  { to: "/metrics", icon: BarChart3, label: "Agent Metrics" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export default function Sidebar() {
  return (
    <aside className="w-56 shrink-0 bg-slate-800 text-slate-200 flex flex-col border-r border-slate-700">
      <div className="p-4 border-b border-slate-700 flex items-center gap-2">
        <div className="w-8 h-8 rounded bg-primary-500 flex items-center justify-center text-white font-bold">A</div>
        <span className="font-semibold">Automation OS</span>
      </div>
      <nav className="p-2 flex-1">
        {nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive ? "bg-primary-600 text-white" : "text-slate-400 hover:bg-slate-700 hover:text-white"
              }`
            }
          >
            <Icon size={18} className="shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
