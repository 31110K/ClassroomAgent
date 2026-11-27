import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  CalendarClock,
  CheckCircle2,
  Clock,
  FileText,
  Layers,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/services/api";
import { formatRiskScore, formatShortDate } from "@/lib/utils";
import { Badge, PriorityBadge, StatusBadge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const STATUS_COLORS = [
  { name: "Completed", key: "completed", color: "#10b981" },
  { name: "In Progress", key: "in_progress", color: "#3b82f6" },
  { name: "Planned", key: "planned", color: "#f59e0b" },
  { name: "Pending", key: "pending", color: "#94a3b8" },
] as const;

export function OverviewPage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: api.getDashboard,
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-72 lg:col-span-2" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-destructive">
          Failed to load dashboard: {(error as Error)?.message || "Unknown error"}
        </CardContent>
      </Card>
    );
  }

  const { stats, upcoming_deadlines, high_risk_assignments, course_distribution, recent_reports } =
    data;

  const pieData = STATUS_COLORS.map((s) => ({
    name: s.name,
    value: stats[s.key],
    color: s.color,
  })).filter((d) => d.value > 0);

  return (
    <div className="space-y-6">
      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Total Assignments
            </CardTitle>
            <Layers className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">{stats.total}</div>
            <p className="mt-1 text-xs text-muted-foreground">
              {stats.uploaded_documents} docs · {stats.generated_solutions} solutions
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Pending & Active
            </CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">
              {stats.pending + stats.planned + stats.in_progress}
            </div>
            <p className="mt-1 text-xs text-muted-foreground">
              {stats.pending} pending · {stats.in_progress} in progress
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Completed
            </CardTitle>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">{stats.completed}</div>
            <p className="mt-1 text-xs text-muted-foreground">
              {stats.total > 0
                ? `${Math.round((stats.completed / stats.total) * 100)}% completion rate`
                : "No assignments yet"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              High Risk
            </CardTitle>
            <AlertTriangle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">{stats.high_risk}</div>
            <p className="mt-1 text-xs text-muted-foreground">
              {stats.overdue} overdue deadlines
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Course-wise Assignment Distribution</CardTitle>
            <CardDescription>
              Breakdown of assignment statuses across your synced courses
            </CardDescription>
          </CardHeader>
          <CardContent>
            {course_distribution.length === 0 ? (
              <div className="flex h-60 items-center justify-center text-sm text-muted-foreground">
                No courses found. Sync Google Classroom or enable Demo Mode in Settings.
              </div>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={course_distribution} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                    <XAxis
                      dataKey="course_name"
                      tick={{ fontSize: 11 }}
                      tickFormatter={(v: string) => (v.length > 16 ? `${v.slice(0, 16)}…` : v)}
                    />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="completed" stackId="a" fill="#10b981" name="Completed" />
                    <Bar dataKey="in_progress" stackId="a" fill="#3b82f6" name="In Progress" />
                    <Bar dataKey="planned" stackId="a" fill="#f59e0b" name="Planned" />
                    <Bar dataKey="pending" stackId="a" fill="#94a3b8" name="Pending" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Status Overview</CardTitle>
            <CardDescription>Current workload distribution</CardDescription>
          </CardHeader>
          <CardContent>
            {pieData.length === 0 ? (
              <div className="flex h-60 items-center justify-center text-sm text-muted-foreground">
                No assignment data available.
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={pieData}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={48}
                        outerRadius={76}
                        paddingAngle={3}
                      >
                        {pieData.map((entry) => (
                          <Cell key={entry.name} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="mt-2 flex flex-wrap justify-center gap-3 text-xs">
                  {pieData.map((d) => (
                    <div key={d.name} className="flex items-center gap-1.5">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: d.color }}
                      />
                      <span className="text-muted-foreground">
                        {d.name}: <strong className="text-foreground">{d.value}</strong>
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Lists Row */}
      <div className="grid gap-4 lg:grid-cols-3">
        {/* Upcoming Deadlines */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Upcoming Deadlines</CardTitle>
              <CardDescription>Earliest due assignments</CardDescription>
            </div>
            <CalendarClock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {upcoming_deadlines.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                No upcoming deadlines.
              </p>
            ) : (
              <div className="space-y-2.5">
                {upcoming_deadlines.map((a) => (
                  <Link
                    key={a.assignment_id}
                    to={`/assignments/${a.assignment_id}`}
                    className="flex items-start justify-between gap-2 rounded-lg border p-2.5 transition-colors hover:bg-accent"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">{a.title}</p>
                      <p className="mt-0.5 truncate text-[11px] text-muted-foreground">
                        {a.course_name}
                      </p>
                    </div>
                    <div className="shrink-0 text-right">
                      <Badge variant={a.is_overdue ? "danger" : "outline"}>
                        {formatShortDate(a.deadline)}
                      </Badge>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* High Risk */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Academic Risk Overview</CardTitle>
              <CardDescription>Assignments requiring immediate attention</CardDescription>
            </div>
            <AlertTriangle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            {high_risk_assignments.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                No high-risk assignments detected.
              </p>
            ) : (
              <div className="space-y-2.5">
                {high_risk_assignments.map((a) => (
                  <Link
                    key={a.assignment_id}
                    to={`/assignments/${a.assignment_id}`}
                    className="flex items-center justify-between gap-2 rounded-lg border p-2.5 transition-colors hover:bg-accent"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">{a.title}</p>
                      <div className="mt-1 flex items-center gap-1.5">
                        <StatusBadge status={a.status} />
                        <PriorityBadge priority={a.priority} />
                      </div>
                    </div>
                    <span className="shrink-0 text-xs font-semibold text-destructive">
                      {formatRiskScore(a.risk_score)}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent AI Reports */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent AI Reports</CardTitle>
              <CardDescription>Latest LangGraph research outputs</CardDescription>
            </div>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {recent_reports.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                No research reports generated yet.
              </p>
            ) : (
              <div className="space-y-2.5">
                {recent_reports.map((r) => (
                  <Link
                    key={r.report_id}
                    to={`/assignments/${r.assignment_id}`}
                    className="flex items-start justify-between gap-2 rounded-lg border p-2.5 transition-colors hover:bg-accent"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">{r.assignment_title}</p>
                      <p className="mt-0.5 truncate text-[11px] text-muted-foreground">
                        {r.topics_count} topics · {r.resources_count} resources
                      </p>
                    </div>
                    <ArrowUpRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
