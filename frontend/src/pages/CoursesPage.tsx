import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BookOpen, Calendar, RefreshCw } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatShortDate } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";

export function CoursesPage() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const { data: courses, isLoading, isError, error } = useQuery({
    queryKey: ["courses"],
    queryFn: api.getCourses,
  });

  const syncMut = useMutation({
    mutationFn: api.syncCourses,
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["courses"] });
      queryClient.invalidateQueries({ queryKey: ["assignments"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast({
        title: "Sync completed",
        description: `${res.courses_synced} courses checked · ${res.inserted} new · ${res.updated} updated`,
        variant: "success",
      });
    },
    onError: (err: Error) => {
      toast({
        title: "Sync failed",
        description: err.message,
        variant: "error",
      });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">Google Classroom Courses</h2>
          <p className="text-xs text-muted-foreground">
            Synchronized courses, completion progress, and upcoming deadlines
          </p>
        </div>
        <Button onClick={() => syncMut.mutate()} disabled={syncMut.isPending} size="sm">
          <RefreshCw className={`h-4 w-4 ${syncMut.isPending ? "animate-spin" : ""}`} />
          {syncMut.isPending ? "Syncing..." : "Sync Courses"}
        </Button>
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-52 w-full" />
          ))}
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-destructive">
            {(error as Error)?.message || "Failed to load courses."}
          </CardContent>
        </Card>
      ) : !courses || courses.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <BookOpen className="mx-auto mb-3 h-8 w-8 text-muted-foreground" />
            <p className="text-sm font-medium">No courses available</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Click Sync Courses to import from Google Classroom, or enable Demo Mode in Settings.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {courses.map((course) => {
            const pct =
              course.total_assignments > 0
                ? Math.round((course.completed_count / course.total_assignments) * 100)
                : 0;
            return (
              <Card key={course.course_id} className="flex flex-col justify-between">
                <CardHeader>
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="text-base leading-snug">{course.course_name}</CardTitle>
                    {course.high_risk_count > 0 && (
                      <Badge variant="danger">{course.high_risk_count} High Risk</Badge>
                    )}
                  </div>
                  <CardDescription>
                    {course.total_assignments} assignments · {course.pending_count} pending
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-1.5">
                    <div className="flex justify-between text-xs">
                      <span className="text-muted-foreground">Completion</span>
                      <span className="font-medium">{pct}%</span>
                    </div>
                    <Progress value={pct} />
                  </div>

                  <div className="flex items-center justify-between border-t pt-3 text-xs">
                    <span className="flex items-center gap-1.5 text-muted-foreground">
                      <Calendar className="h-3.5 w-3.5" />
                      {formatShortDate(course.next_deadline)}
                    </span>
                    <Link
                      to={`/assignments?course=${encodeURIComponent(course.course_name)}`}
                      className="font-medium text-primary hover:underline"
                    >
                      View Assignments
                    </Link>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
