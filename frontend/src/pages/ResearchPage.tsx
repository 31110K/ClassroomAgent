import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BookMarked, ExternalLink, Library, ListChecks } from "lucide-react";
import { api } from "@/services/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function ResearchPage() {
  const [selectedId, setSelectedId] = useState("");

  const { data: assignments, isLoading: listLoading } = useQuery({
    queryKey: ["assignments"],
    queryFn: () => api.getAssignments({ sort_by: "recent" }),
  });

  useEffect(() => {
    if (!selectedId && assignments && assignments.length > 0) {
      const withRep = assignments.find((a) => a.has_report) ?? assignments[0];
      setSelectedId(withRep.assignment_id);
    }
  }, [assignments, selectedId]);

  const { data: detail, isLoading: detailLoading } = useQuery({
    queryKey: ["assignment", selectedId],
    queryFn: () => api.getAssignment(selectedId),
    enabled: Boolean(selectedId),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">Research & Resources</h2>
          <p className="text-xs text-muted-foreground">
            Curated study topics, verified references, and implementation roadmaps
          </p>
        </div>

        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="h-9 max-w-xs rounded-lg border border-input bg-background px-3 text-sm"
          aria-label="Select assignment for research"
        >
          {(assignments ?? []).map((a) => (
            <option key={a.assignment_id} value={a.assignment_id}>
              {a.title}
            </option>
          ))}
        </select>
      </div>

      {listLoading || detailLoading ? (
        <Skeleton className="h-72 w-full" />
      ) : !detail?.report ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Library className="mx-auto mb-3 h-8 w-8 text-muted-foreground" />
            <p className="text-sm font-medium">No research report for this assignment yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Open the assignment detail page or AI Study Planner to run the Research Agent.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BookMarked className="h-4 w-4 text-primary" />
                Research Topics
              </CardTitle>
              <CardDescription>{detail.course_name}</CardDescription>
            </CardHeader>
            <CardContent>
              {detail.report.topics.length === 0 ? (
                <p className="text-xs text-muted-foreground">No topics identified.</p>
              ) : (
                <ul className="space-y-2 text-sm">
                  {detail.report.topics.map((topic, i) => (
                    <li key={i} className="rounded-lg border bg-muted/30 px-3 py-2 text-xs font-medium">
                      {topic}
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Recommended Resources</CardTitle>
              <CardDescription>
                Authoritative references without fabricated links
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {detail.report.resources.length === 0 ? (
                <p className="py-4 text-xs text-muted-foreground">
                  No external resources were returned for this assignment.
                </p>
              ) : (
                detail.report.resources.map((res, idx) => (
                  <div key={idx} className="rounded-xl border p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      {res.url ? (
                        <a
                          href={res.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline"
                        >
                          {res.title}
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      ) : (
                        <span className="text-sm font-semibold">{res.title}</span>
                      )}
                      {res.source_name && <Badge variant="outline">{res.source_name}</Badge>}
                    </div>
                    <p className="mt-1.5 text-xs text-muted-foreground">{res.why_useful}</p>
                  </div>
                ))
              )}

              <div className="border-t pt-4">
                <h4 className="mb-2.5 flex items-center gap-2 text-xs font-semibold">
                  <ListChecks className="h-4 w-4 text-primary" />
                  Implementation Steps
                </h4>
                <ol className="list-decimal space-y-1.5 pl-5 text-xs text-muted-foreground">
                  {detail.report.implementation_steps.map((step, idx) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ol>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
