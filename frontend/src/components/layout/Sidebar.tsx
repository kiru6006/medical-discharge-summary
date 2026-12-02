import React from "react";
import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  UserPlus,
  ClipboardCheck,
  ShieldCheck,
  ChevronLeft,
  ChevronRight,
  HeartPulse,
  FlaskConical,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ collapsed, onToggle }) => {
  const location = useLocation();

  const navItems = [
    { label: "Physician Dashboard", path: "/dashboard", icon: LayoutDashboard },
    { label: "Patient Directory", path: "/patients", icon: Users },
    { label: "Register / Admit", path: "/patients/register", icon: UserPlus },
    { label: "Pending Reviews", path: "/reviews", icon: ClipboardCheck },
    { label: "Research Verification", path: "/research", icon: FlaskConical },
    { label: "Audit Trail", path: "/audit", icon: ShieldCheck },
  ];

  return (
    <aside
      className={cn(
        "relative flex flex-col border-r bg-white transition-all duration-200 ease-in-out z-20",
        collapsed ? "w-16" : "w-64"
      )}
    >
      {/* Brand Header */}
      <div className="flex h-16 items-center justify-between border-b px-4">
        {!collapsed ? (
          <Link to="/dashboard" className="flex items-center gap-2 font-semibold text-slate-900 tracking-tight">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm">
              <HeartPulse className="h-5 w-5" />
            </div>
            <div className="flex flex-col">
              <span className="text-sm font-bold text-slate-900 leading-tight">CardioAgent HIS</span>
              <span className="text-[11px] text-slate-500 leading-tight">Patient 360° & AI</span>
            </div>
          </Link>
        ) : (
          <Link to="/dashboard" className="mx-auto flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm">
            <HeartPulse className="h-5 w-5" />
          </Link>
        )}
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 space-y-1 p-3">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive =
            location.pathname === item.path ||
            (item.path === "/dashboard" && location.pathname === "/") ||
            (item.path === "/patients" &&
              location.pathname.startsWith("/patients/") &&
              location.pathname !== "/patients/register");

          return (
            <Link
              key={item.path}
              to={item.path}
              title={collapsed ? item.label : undefined}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-blue-50 text-blue-700 font-semibold"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              )}
            >
              <Icon className={cn("h-5 w-5 flex-shrink-0", isActive ? "text-blue-600" : "text-slate-500")} />
              {!collapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Collapse Toggle Button */}
      <div className="border-t p-3">
        <button
          onClick={onToggle}
          className="flex w-full items-center justify-center gap-2 rounded-md border border-slate-200 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100 transition-colors"
        >
          {collapsed ? (
            <ChevronRight className="h-4 w-4" />
          ) : (
            <>
              <ChevronLeft className="h-4 w-4" />
              <span>Collapse Sidebar</span>
            </>
          )}
        </button>
      </div>
    </aside>
  );
};
