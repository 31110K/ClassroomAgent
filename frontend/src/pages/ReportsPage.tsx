import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowUpRight, FileSpreadsheet, Search } from "lucide-react";
import { api } from "@/services/api";
import { formatDateTime, formatRiskScore } from "@/lib/utils";
import { Badge, PriorityBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

export function ReportsPage() {
  const [search, setSearch] = useState("");
  const { data: reports, isLoading, isError, error } = useQuery({
    queryKey: ["reports"],
    queryFn: api.getReports,
  });

  const filtered = (reports ?? []).filter((r) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      r.assignment_title.toLowerCase().includes(q) ||
      r.course_name.toLowerCase().includes(q) ||
      r.summary.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">Generated Reports</h2>
          <p className="text-xs text-muted-foreground">
            Historical research reports and risk assessments stored in SQLite
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter reports..."
            className="pl-8"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-8 text-center text-sm text-destructive">
            {(error as Error)?.message || "Failed to load reports."}
          </CardContent>
        </Card>
      ) : filtered.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <FileSpreadsheet className="mx-auto mb-3 h-8 w-8 text-muted-foreground" />
            <p className="text-sm font-medium">No reports found</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Generate a study plan on any assignment to produce a research report.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {filtered.map((r) => (
            <Card key={r.report_id}>
              <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Link
                      to={`/assignments/${r.assignment_id}`}
                      className="text-sm font-semibold hover:text-primary"
                    >
                      {r.assignment_title}
                    </Link>
                    <Badge variant="outline">{r.course_name}</Badge>
                    <PriorityBadge priority={r.priority} />
                  </div>
                  <p className="truncate text-xs text-muted-foreground">{r.summary}</p>
                  <p className="text-[11px] text-muted-foreground">
                    Created {formatDateTime(r.created_at)} · {r.topics_count} topics ·{" "}
                    {r.resources_count} resources · Risk {formatRiskScore(r.risk_score)}
                  </p>
                </div>

                <Link to={`/assignments/${r.assignment_id}`}>
                  <Button variant="outline" size="sm">
                    View Report
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
