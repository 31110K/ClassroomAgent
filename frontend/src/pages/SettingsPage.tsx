import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Database, KeyRound, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const { data, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: api.getSettings,
  });

  const seedMut = useMutation({
    mutationFn: api.seedDemoData,
    onSuccess: () => {
      queryClient.invalidateQueries();
      toast({
        title: "Demo database seeded",
        description: "Sample courses, assignments, reports, and plans are ready.",
        variant: "success",
      });
    },
    onError: (err: Error) => toast({ title: "Seed failed", description: err.message, variant: "error" }),
  });

  if (isLoading || !data) {
    return <Skeleton className="h-64 w-full" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold tracking-tight">Settings &amp; Environment</h2>
        <p className="text-xs text-muted-foreground">
          Local workspace configuration, API readiness, and SQLite database status
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-primary" />
              Integrations &amp; AI Models
            </CardTitle>
            <CardDescription>Server-side environment status (secrets never exposed)</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Gemini API Key</span>
              {data.gemini_configured ? (
                <Badge variant="success">
                  <CheckCircle2 className="mr-1 h-3 w-3" /> Configured
                </Badge>
              ) : (
                <Badge variant="danger">
                  <ShieldAlert className="mr-1 h-3 w-3" /> Missing
                </Badge>
              )}
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Google OAuth Credentials</span>
              <Badge variant={data.google_credentials_present ? "success" : "warning"}>
                {data.google_credentials_present ? "Present" : "Not Found"}
              </Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Google OAuth Token</span>
              <Badge variant={data.google_token_present ? "success" : "warning"}>
                {data.google_token_present ? "Present" : "Not Found"}
              </Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Planner / Solver Models</span>
              <span className="font-mono text-[11px] text-muted-foreground">
                {data.gemini_model} / {data.solver_model}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-primary" />
              Storage &amp; Demo Workspace
            </CardTitle>
            <CardDescription>SQLite persistence and offline demonstration mode</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="rounded-lg border p-3">
              <p className="text-muted-foreground">Active SQLite Database</p>
              <p className="mt-1 break-all font-mono text-[11px]">{data.db_path}</p>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Demo Mode</span>
              <Badge variant={data.demo_mode ? "warning" : "secondary"}>
                {data.demo_mode ? "Enabled" : "Disabled"}
              </Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span>Max Upload Size</span>
              <span className="font-medium">{data.max_upload_size_mb} MB</span>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => seedMut.mutate()}
              disabled={seedMut.isPending}
              className="w-full"
            >
              <RefreshCw className={`h-4 w-4 ${seedMut.isPending ? "animate-spin" : ""}`} />
              Refresh Isolated Demo Database
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
