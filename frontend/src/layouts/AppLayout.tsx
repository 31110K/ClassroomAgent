import React, { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Bell,
  BookOpen,
  BrainCircuit,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  LayoutDashboard,
  Library,
  Menu,
  Moon,
  Search,
  Settings,
  Sun,
  User,
  X,
} from "lucide-react";
import { api } from "@/services/api";
import { useTheme } from "@/context/ThemeContext";
import { cn, formatRiskScore } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/assignments", label: "Assignments", icon: CheckSquare },
  { to: "/courses", label: "Courses", icon: BookOpen },
  { to: "/planner", label: "AI Study Planner", icon: BrainCircuit },
  { to: "/research", label: "Research & Resources", icon: Library },
  { to: "/solver", label: "Assignment Solver", icon: FileText },
  { to: "/reports", label: "Reports", icon: FileSpreadsheet },
  { to: "/settings", label: "Settings", icon: Settings },
];

function getPageMeta(pathname: string): { title: string; breadcrumb: string } {
  if (pathname === "/") return { title: "Overview", breadcrumb: "Workspace / Overview" };
  if (pathname.startsWith("/assignments/"))
    return { title: "Assignment Detail", breadcrumb: "Workspace / Assignments / Detail" };
  const found = NAV_ITEMS.find((n) => n.to !== "/" && pathname.startsWith(n.to));
  if (found) return { title: found.label, breadcrumb: `Workspace / ${found.label}` };
  return { title: "ClassroomAgent", breadcrumb: "Workspace" };
}

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  const { data: dashboard } = useQuery({
    queryKey: ["dashboard"],
    queryFn: api.getDashboard,
    staleTime: 30_000,
  });

  const meta = getPageMeta(location.pathname);
  const highRiskList = dashboard?.high_risk_assignments ?? [];

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    navigate(q ? `/assignments?search=${encodeURIComponent(q)}` : "/assignments");
  };

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Mobile Overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Persistent Sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r bg-card transition-all duration-200 lg:static",
          collapsed ? "w-[68px]" : "w-64",
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        {/* Brand */}
        <div className="flex h-14 items-center justify-between border-b px-3.5">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <GraduationCap className="h-4 w-4" />
            </div>
            {!collapsed && (
              <div className="truncate">
                <p className="text-sm font-semibold tracking-tight">ClassroomAgent</p>
                <p className="text-[11px] text-muted-foreground">AI Academic Suite</p>
              </div>
            )}
          </div>
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="hidden rounded-md p-1 text-muted-foreground hover:bg-accent hover:text-foreground lg:inline-flex"
            aria-label="Toggle sidebar"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
          <button
            onClick={() => setMobileOpen(false)}
            className="rounded-md p-1 text-muted-foreground hover:bg-accent lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 overflow-y-auto p-2.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-primary/10 text-primary"
                      : "text-muted-foreground hover:bg-accent hover:text-foreground",
                    collapsed && "justify-center px-2"
                  )
                }
                title={collapsed ? item.label : undefined}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* User / Profile Footer */}
        <div className="border-t p-3">
          <div
            className={cn(
              "flex items-center gap-2.5 rounded-lg p-1.5",
              collapsed && "justify-center"
            )}
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-secondary-foreground">
              <User className="h-4 w-4" />
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium">Local Student</p>
                <p className="truncate text-[11px] text-muted-foreground">
                  {dashboard?.demo_mode ? "Demo Workspace" : "SQLite Workspace"}
                </p>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Header */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b bg-background/95 px-4 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </Button>
            <div>
              <p className="text-[11px] text-muted-foreground">{meta.breadcrumb}</p>
              <h1 className="text-sm font-semibold leading-tight">{meta.title}</h1>
            </div>
            {dashboard?.demo_mode && (
              <Badge variant="warning" className="hidden sm:inline-flex">
                Demo Mode
              </Badge>
            )}
          </div>

          <div className="flex items-center gap-2">
            <form onSubmit={handleGlobalSearch} className="relative hidden md:block">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search assignments..."
                className="w-56 pl-8 lg:w-64"
              />
            </form>

            {/* Notifications */}
            <div className="relative">
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="High risk notifications"
              >
                <Bell className="h-4 w-4" />
                {highRiskList.length > 0 && (
                  <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-destructive" />
                )}
              </Button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border bg-card p-3 shadow-lg">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs font-semibold">High-Risk Alerts</span>
                    <Badge variant="danger">{highRiskList.length}</Badge>
                  </div>
                  {highRiskList.length === 0 ? (
                    <p className="py-3 text-center text-xs text-muted-foreground">
                      No high-risk assignments right now.
                    </p>
                  ) : (
                    <div className="max-h-64 space-y-2 overflow-y-auto">
                      {highRiskList.map((a) => (
                        <button
                          key={a.assignment_id}
                          onClick={() => {
                            setNotifOpen(false);
                            navigate(`/assignments/${a.assignment_id}`);
                          }}
                          className="w-full rounded-lg border p-2 text-left text-xs transition-colors hover:bg-accent"
                        >
                          <p className="truncate font-medium">{a.title}</p>
                          <p className="mt-0.5 text-muted-foreground">
                            {a.course_name} · Risk {formatRiskScore(a.risk_score)}
                          </p>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Theme Toggle */}
            <Button
              variant="ghost"
              size="icon"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
          </div>
        </header>

        {/* Page Outlet */}
        <main className="flex-1 p-4 lg:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
