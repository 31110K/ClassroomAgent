import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowUpRight,
  Calendar,
  LayoutGrid,
  List,
  Search,
} from "lucide-react";
import { api } from "@/services/api";
import { formatDateTime, formatRiskScore } from "@/lib/utils";
import { Badge, PriorityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

export function AssignmentsPage() {
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [courseFilter, setCourseFilter] = useState(searchParams.get("course") || "");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [sortBy, setSortBy] = useState("deadline");
  const [view, setView] = useState<"table" | "cards">("table");

  const { data: assignments, isLoading, isError, error } = useQuery({
    queryKey: ["assignments", search, courseFilter, statusFilter, priorityFilter, sortBy],
    queryFn: () =>
      api.getAssignments({
        search: search || undefined,
        course: courseFilter || undefined,
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        sort_by: sortBy,
      }),
  });

  const { data: courses } = useQuery({
    queryKey: ["courses"],
    queryFn: api.getCourses,
  });

  const courseNames = useMemo(
    () => (courses ? courses.map((c) => c.course_name) : []),
    [courses]
  );

  return (
    <div className="space-y-5">
      {/* Filter Toolbar */}
      <Card>
        <CardContent className="flex flex-wrap items-center gap-3 p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search title, course, or description..."
              className="pl-8"
            />
          </div>

          <select
            value={courseFilter}
            onChange={(e) => setCourseFilter(e.target.value)}
            className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            aria-label="Filter by course"
          >
            <option value="">All Courses</option>
            {courseNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            aria-label="Filter by status"
          >
            <option value="">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="planned">Planned</option>
            <option value="in_progress">In Progress</option>
            <option value="completed">Completed</option>
          </select>

          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            aria-label="Filter by priority"
          >
            <option value="">All Priorities</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            aria-label="Sort assignments"
          >
            <option value="deadline">Sort: Deadline</option>
            <option value="risk">Sort: Highest Risk</option>
            <option value="recent">Sort: Most Recent</option>
          </select>

          <div className="flex items-center rounded-lg border p-0.5">
            <Button
              variant={view === "table" ? "secondary" : "ghost"}
              size="sm"
              onClick={() => setView("table")}
              aria-label="Table view"
            >
              <List className="h-4 w-4" />
            </Button>
            <Button
              variant={view === "cards" ? "secondary" : "ghost"}
              size="sm"
              onClick={() => setView("cards")}
              aria-label="Card view"
            >
              <LayoutGrid className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Content */}
      {isLoading ? (
        <div className="space-y-2">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-14 w-full" />
          ))}
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-8 text-center text-sm text-destructive">
            {(error as Error)?.message || "Failed to load assignments."}
          </CardContent>
        </Card>
      ) : !assignments || assignments.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-sm font-medium">No assignments match your filters</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Try clearing filters or syncing your Google Classroom courses.
            </p>
          </CardContent>
        </Card>
      ) : view === "table" ? (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b bg-muted/40 text-xs text-muted-foreground">
                <tr>
                  <th className="px-4 py-3 font-medium">Assignment</th>
                  <th className="px-4 py-3 font-medium">Course</th>
                  <th className="px-4 py-3 font-medium">Deadline</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Priority</th>
                  <th className="px-4 py-3 font-medium">Risk</th>
                  <th className="px-4 py-3 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {assignments.map((a) => (
                  <tr key={a.assignment_id} className="transition-colors hover:bg-muted/30">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <Link
                          to={`/assignments/${a.assignment_id}`}
                          className="font-medium hover:text-primary"
                        >
                          {a.title}
                        </Link>
                        {a.is_overdue && <Badge variant="danger">Overdue</Badge>}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{a.course_name}</td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {formatDateTime(a.deadline)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={a.status} />
                    </td>
                    <td className="px-4 py-3">
                      <PriorityBadge priority={a.priority} />
                    </td>
                    <td className="px-4 py-3 text-xs font-medium">
                      {formatRiskScore(a.risk_score)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/assignments/${a.assignment_id}`}>
                        <Button variant="ghost" size="sm">
                          Open
                          <ArrowUpRight className="h-3.5 w-3.5" />
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {assignments.map((a) => (
            <Card key={a.assignment_id} className="flex flex-col justify-between">
              <CardContent className="space-y-3 p-5">
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-medium text-muted-foreground">
                    {a.course_name}
                  </span>
                  <StatusBadge status={a.status} />
                </div>
                <div>
                  <Link
                    to={`/assignments/${a.assignment_id}`}
                    className="text-sm font-semibold hover:text-primary"
                  >
                    {a.title}
                  </Link>
                  <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">
                    {a.description || "No description provided."}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <PriorityBadge priority={a.priority} />
                  <Badge variant="outline">Risk {formatRiskScore(a.risk_score)}</Badge>
                  {a.is_overdue && <Badge variant="danger">Overdue</Badge>}
                </div>
                <div className="flex items-center justify-between border-t pt-3 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5" />
                    {formatDateTime(a.deadline)}
                  </span>
                  <Link
                    to={`/assignments/${a.assignment_id}`}
                    className="font-medium text-primary hover:underline"
                  >
                    Details
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
