import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  BrainCircuit,
  CheckCircle2,
  Circle,
  ExternalLink,
  FileText,
  Loader2,
  Play,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDateTime, formatRiskScore } from "@/lib/utils";
import { Badge, PriorityBadge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";

export function AssignmentDetailPage() {
  const { assignmentId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const { data: detail, isLoading, isError, error } = useQuery({
    queryKey: ["assignment", assignmentId],
    queryFn: () => api.getAssignment(assignmentId),
    enabled: Boolean(assignmentId),
  });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["assignment", assignmentId] });
    queryClient.invalidateQueries({ queryKey: ["assignments"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const statusMut = useMutation({
    mutationFn: (status: string) => api.updateAssignmentStatus(assignmentId, status),
    onSuccess: () => {
      refresh();
      toast({ title: "Status updated", variant: "success" });
    },
    onError: (err: Error) => toast({ title: "Update failed", description: err.message, variant: "error" }),
  });

  const taskToggleMut = useMutation({
    mutationFn: ({ idx, completed }: { idx: number; completed: boolean }) =>
      api.togglePlanTask(assignmentId, idx, completed),
    onSuccess: () => refresh(),
    onError: (err: Error) => toast({ title: "Failed to save task", description: err.message, variant: "error" }),
  });

  const workflowMut = useMutation({
    mutationFn: async (action: "analyze" | "plan" | "execute") => {
      if (action === "analyze") return api.analyzeAssignment(assignmentId);
      if (action === "plan") return api.planAssignment(assignmentId);
      return api.executeAssignment(assignmentId);
    },
    onSuccess: (res) => {
      toast({ title: "Workflow started", description: res.message, variant: "info" });
      setTimeout(refresh, 2500);
    },
    onError: (err: Error) =>
      toast({ title: "Workflow error", description: err.message, variant: "error" }),
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (isError || !detail) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-destructive">
          {(error as Error)?.message || "Assignment not found."}
        </CardContent>
      </Card>
    );
  }

  const tasks = detail.plan?.tasks ?? [];
  const completedTasks = tasks.filter((t) => t.completed).length;
  const planProgress = tasks.length > 0 ? Math.round((completedTasks / tasks.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="ghost" size="sm" onClick={() => navigate("/assignments")}>
          <ArrowLeft className="h-4 w-4" />
          Back to Assignments
        </Button>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={workflowMut.isPending}
            onClick={() => workflowMut.mutate("analyze")}
          >
            {workflowMut.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ShieldAlert className="h-4 w-4" />
            )}
            Analyze Risk
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={workflowMut.isPending}
            onClick={() => workflowMut.mutate("plan")}
          >
            <BrainCircuit className="h-4 w-4" />
            Generate Study Plan
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={statusMut.isPending}
            onClick={() => statusMut.mutate("in_progress")}
          >
            <Play className="h-4 w-4" />
            Start Execution
          </Button>
          <Link to={`/solver?assignmentId=${detail.assignment_id}`}>
            <Button size="sm">
              <Sparkles className="h-4 w-4" />
              Solve Document
            </Button>
          </Link>
        </div>
      </div>

      {/* Header Card */}
      <Card>
        <CardContent className="space-y-4 p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1">
              <p className="text-xs font-medium text-muted-foreground">{detail.course_name}</p>
              <h2 className="text-xl font-semibold tracking-tight">{detail.title}</h2>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={detail.status} />
              <PriorityBadge priority={detail.priority} />
              <Badge variant="outline">Risk {formatRiskScore(detail.risk_score)}</Badge>
              {detail.is_overdue && <Badge variant="danger">Overdue</Badge>}
            </div>
          </div>

          <p className="whitespace-pre-wrap text-sm text-muted-foreground">
            {detail.description || "No description provided."}
          </p>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t pt-4 text-xs">
            <div className="flex flex-wrap items-center gap-4 text-muted-foreground">
              <span>Deadline: {formatDateTime(detail.deadline)}</span>
              {detail.classroom_link && (
                <a
                  href={detail.classroom_link}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                >
                  Open in Google Classroom
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>

            <div className="flex items-center gap-2">
              <span className="text-muted-foreground">Status:</span>
              <select
                value={detail.status}
                onChange={(e) => statusMut.mutate(e.target.value)}
                className="h-8 rounded-md border border-input bg-background px-2.5 text-xs"
                aria-label="Assignment status"
              >
                <option value="pending">Pending</option>
                <option value="planned">Planned</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Study Plan & Research Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Study Plan */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>AI Study Plan</CardTitle>
                <CardDescription>
                  {tasks.length > 0
                    ? `${completedTasks} of ${tasks.length} tasks completed`
                    : "Run Generate Study Plan to build an actionable checklist"}
                </CardDescription>
              </div>
              {tasks.length > 0 && (
                <span className="text-xs font-semibold text-primary">{planProgress}%</span>
              )}
            </div>
            {tasks.length > 0 && <Progress value={planProgress} className="mt-2" />}
          </CardHeader>
          <CardContent>
            {tasks.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                No study plan generated yet.
              </p>
            ) : (
              <div className="space-y-2.5">
                {tasks.map((task, idx) => (
                  <button
                    key={`${task.title}-${idx}`}
                    onClick={() =>
                      taskToggleMut.mutate({ idx, completed: !task.completed })
                    }
                    className="flex w-full items-start gap-3 rounded-lg border p-3 text-left transition-colors hover:bg-accent"
                  >
                    {task.completed ? (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                    ) : (
                      <Circle className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <p
                          className={`text-xs font-medium ${
                            task.completed ? "line-through text-muted-foreground" : ""
                          }`}
                        >
                          {task.title}
                        </p>
                        <span className="shrink-0 text-[11px] text-muted-foreground">
                          {task.estimated_minutes}m
                        </span>
                      </div>
                      <p className="mt-0.5 text-xs text-muted-foreground">{task.description}</p>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Research & Resources */}
        <Card>
          <CardHeader>
            <CardTitle>Research & Recommendations</CardTitle>
            <CardDescription>
              Topics, academic references, and implementation guidance
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!detail.report ? (
              <p className="py-6 text-center text-xs text-muted-foreground">
                No research report available yet.
              </p>
            ) : (
              <>
                <div>
                  <p className="mb-2 text-xs font-semibold">Key Topics</p>
                  <div className="flex flex-wrap gap-1.5">
                    {detail.report.topics.map((t) => (
                      <Badge key={t} variant="secondary">
                        {t}
                      </Badge>
                    ))}
                  </div>
                </div>

                <div>
                  <p className="mb-2 text-xs font-semibold">Recommended Resources</p>
                  {detail.report.resources.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No external resources listed.</p>
                  ) : (
                    <div className="space-y-2">
                      {detail.report.resources.map((r, i) => (
                        <div key={i} className="rounded-lg border p-2.5 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            {r.url ? (
                              <a
                                href={r.url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                              >
                                {r.title}
                                <ExternalLink className="h-3 w-3" />
                              </a>
                            ) : (
                              <span className="font-medium">{r.title}</span>
                            )}
                            {r.source_name && (
                              <Badge variant="outline">{r.source_name}</Badge>
                            )}
                          </div>
                          {r.why_useful && (
                            <p className="mt-1 text-muted-foreground">{r.why_useful}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div>
                  <p className="mb-2 text-xs font-semibold">Implementation Steps</p>
                  <ol className="list-decimal space-y-1 pl-4 text-xs text-muted-foreground">
                    {detail.report.implementation_steps.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ol>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Document Status */}
      <Card>
        <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
          <div className="flex items-center gap-3">
            <FileText className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-sm font-medium">Assignment Document & Solution</p>
              <p className="text-xs text-muted-foreground">
                {detail.document_uploaded
                  ? "Document uploaded and linked to this assignment."
                  : "No assignment document uploaded yet."}
              </p>
            </div>
          </div>
          <Link to={`/solver?assignmentId=${detail.assignment_id}`}>
            <Button variant="outline" size="sm">
              Open in Assignment Solver
            </Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
