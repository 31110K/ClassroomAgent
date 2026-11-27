import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrainCircuit, CheckCircle2, Circle, Clock, Loader2 } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Badge, PriorityBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";

export function PlannerPage() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  const [selectedId, setSelectedId] = useState<string>("");

  const { data: assignments, isLoading: listLoading } = useQuery({
    queryKey: ["assignments"],
    queryFn: () => api.getAssignments({ sort_by: "deadline" }),
  });

  useEffect(() => {
    if (!selectedId && assignments && assignments.length > 0) {
      const planned = assignments.find((a) => a.has_plan) ?? assignments[0];
      setSelectedId(planned.assignment_id);
    }
  }, [assignments, selectedId]);

  const { data: detail, isLoading: detailLoading } = useQuery({
    queryKey: ["assignment", selectedId],
    queryFn: () => api.getAssignment(selectedId),
    enabled: Boolean(selectedId),
  });

  const generateMut = useMutation({
    mutationFn: () => api.planAssignment(selectedId),
    onSuccess: (res) => {
      toast({ title: "LangGraph Planner Running", description: res.message, variant: "info" });
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["assignment", selectedId] });
      }, 3000);
    },
    onError: (err: Error) => toast({ title: "Planner Error", description: err.message, variant: "error" }),
  });

  const toggleMut = useMutation({
    mutationFn: ({ idx, completed }: { idx: number; completed: boolean }) =>
      api.togglePlanTask(selectedId, idx, completed),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["assignment", selectedId] });
    },
    onError: (err: Error) => toast({ title: "Save failed", description: err.message, variant: "error" }),
  });

  const tasks = detail?.plan?.tasks ?? [];
  const totalMinutes = tasks.reduce((acc, t) => acc + (t.estimated_minutes || 0), 0);
  const completedCount = tasks.filter((t) => t.completed).length;
  const pct = tasks.length > 0 ? Math.round((completedCount / tasks.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">AI Study Planner</h2>
          <p className="text-xs text-muted-foreground">
            Interactive LangGraph study plans with persisted task progress
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="h-9 max-w-xs rounded-lg border border-input bg-background px-3 text-sm"
            aria-label="Select assignment"
          >
            {(assignments ?? []).map((a) => (
              <option key={a.assignment_id} value={a.assignment_id}>
                {a.title}
              </option>
            ))}
          </select>

          <Button
            size="sm"
            disabled={!selectedId || generateMut.isPending}
            onClick={() => generateMut.mutate()}
          >
            {generateMut.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <BrainCircuit className="h-4 w-4" />
            )}
            {generateMut.isPending ? "Running Workflow..." : "Generate AI Plan"}
          </Button>
        </div>
      </div>

      {listLoading || detailLoading ? (
        <Skeleton className="h-72 w-full" />
      ) : !detail ? (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            Select an assignment to view or generate its AI study plan.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Context & Metrics */}
          <Card>
            <CardHeader>
              <CardTitle>{detail.title}</CardTitle>
              <CardDescription>{detail.course_name}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border p-3">
                  <p className="text-muted-foreground">Estimated Effort</p>
                  <p className="mt-1 flex items-center gap-1 text-base font-semibold">
                    <Clock className="h-4 w-4 text-primary" />
                    {Math.floor(totalMinutes / 60)}h {totalMinutes % 60}m
                  </p>
                </div>
                <div className="rounded-lg border p-3">
                  <p className="text-muted-foreground">Progress</p>
                  <p className="mt-1 text-base font-semibold">{pct}%</p>
                </div>
              </div>
              <Progress value={pct} />

              {detail.report?.topics && detail.report.topics.length > 0 && (
                <div>
                  <p className="mb-2 text-xs font-semibold">Identified Topics</p>
                  <div className="flex flex-wrap gap-1.5">
                    {detail.report.topics.map((t) => (
                      <Badge key={t} variant="secondary">
                        {t}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Task Checklist */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Execution Tasks</CardTitle>
              <CardDescription>
                Click any task to toggle completion (saved directly to SQLite)
              </CardDescription>
            </CardHeader>
            <CardContent>
              {tasks.length === 0 ? (
                <div className="py-10 text-center text-xs text-muted-foreground">
                  No tasks generated for this assignment yet. Click{" "}
                  <strong>Generate AI Plan</strong> to run the LangGraph workflow.
                </div>
              ) : (
                <div className="space-y-2.5">
                  {tasks.map((task, idx) => (
                    <button
                      key={`${task.title}-${idx}`}
                      onClick={() =>
                        toggleMut.mutate({ idx, completed: !task.completed })
                      }
                      className="flex w-full items-start gap-3 rounded-xl border p-3.5 text-left transition-colors hover:bg-accent"
                    >
                      {task.completed ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                      ) : (
                        <Circle className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
                      )}
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span
                            className={`text-sm font-medium ${
                              task.completed ? "line-through text-muted-foreground" : ""
                            }`}
                          >
                            {task.title}
                          </span>
                          <div className="flex items-center gap-2">
                            <PriorityBadge priority={task.priority} />
                            <Badge variant="outline">{task.category}</Badge>
                            <span className="text-xs text-muted-foreground">
                              {task.estimated_minutes} min
                            </span>
                          </div>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">{task.description}</p>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
