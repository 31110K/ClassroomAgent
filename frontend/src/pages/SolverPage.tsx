import React, { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import {
  CheckCircle2,
  Download,
  FileText,
  Loader2,
  Sparkles,
  UploadCloud,
  XCircle,
} from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

const STAGES = [
  { key: "uploading", label: "1. Uploading document" },
  { key: "extracting_text", label: "2. Extracting text" },
  { key: "identifying_questions", label: "3. Identifying questions" },
  { key: "generating_answers", label: "4. Generating answers" },
  { key: "preparing_document", label: "5. Preparing final document" },
];

const MAX_BYTES = 25 * 1024 * 1024;

export function SolverPage() {
  const [searchParams] = useSearchParams();
  const { toast } = useToast();

  const [assignmentId, setAssignmentId] = useState(searchParams.get("assignmentId") || "");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);

  const { data: assignments } = useQuery({
    queryKey: ["assignments"],
    queryFn: () => api.getAssignments({ sort_by: "recent" }),
  });

  const { data: job } = useQuery({
    queryKey: ["solver-job", jobId],
    queryFn: () => api.getSolverJob(jobId!),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "queued" || status === "running" ? 1500 : false;
    },
  });

  useEffect(() => {
    if (job?.status === "completed") {
      toast({
        title: "Solution DOCX ready",
        description: "All extracted questions have been processed.",
        variant: "success",
      });
    } else if (job?.status === "failed") {
      toast({
        title: "Solver failed",
        description: job.error || "Document processing failed.",
        variant: "error",
      });
    }
  }, [job?.status, job?.error, toast]);

  const uploadMut = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error("Please select a PDF or DOCX file first.");
      return api.uploadForSolver(selectedFile, assignmentId || undefined);
    },
    onSuccess: (createdJob) => {
      setJobId(createdJob.job_id);
      toast({ title: "Document uploaded", description: "Solver workflow started.", variant: "info" });
    },
    onError: (err: Error) => {
      toast({ title: "Upload failed", description: err.message, variant: "error" });
    },
  });

  const validateAndSetFile = (file: File | null) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      toast({
        title: "Unsupported file",
        description: "Please upload a PDF (.pdf) or Word (.docx) document.",
        variant: "error",
      });
      return;
    }
    if (file.size === 0 || file.size > MAX_BYTES) {
      toast({
        title: "Invalid file size",
        description: "File must be non-empty and under 25 MB.",
        variant: "error",
      });
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0] ?? null;
    validateAndSetFile(file);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold tracking-tight">Assignment Solver</h2>
        <p className="text-xs text-muted-foreground">
          Upload an assignment PDF or DOCX to extract questions, generate theory &amp; code answers, and export a formatted DOCX
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Upload Panel */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle>Document Upload</CardTitle>
            <CardDescription>PDF or DOCX up to 25 MB</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">
                Link to Assignment (Optional)
              </label>
              <select
                value={assignmentId}
                onChange={(e) => setAssignmentId(e.target.value)}
                className="h-9 w-full rounded-lg border border-input bg-background px-3 text-xs"
              >
                <option value="">Standalone Document</option>
                {(assignments ?? []).map((a) => (
                  <option key={a.assignment_id} value={a.assignment_id}>
                    {a.title}
                  </option>
                ))}
              </select>
            </div>

            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition-colors ${
                dragActive ? "border-primary bg-primary/5" : "border-border"
              }`}
            >
              <UploadCloud className="mb-2 h-8 w-8 text-muted-foreground" />
              <p className="text-xs font-medium">Drag &amp; drop PDF or DOCX here</p>
              <p className="mt-1 text-[11px] text-muted-foreground">or browse from your computer</p>
              <label className="mt-3 cursor-pointer">
                <span className="inline-flex h-8 items-center rounded-md border bg-background px-3 text-xs font-medium hover:bg-accent">
                  Choose File
                </span>
                <input
                  type="file"
                  accept=".pdf,.docx"
                  className="hidden"
                  onChange={(e) => validateAndSetFile(e.target.files?.[0] ?? null)}
                />
              </label>
            </div>

            {selectedFile && (
              <div className="flex items-center justify-between rounded-lg border bg-muted/30 p-3 text-xs">
                <div className="flex min-w-0 items-center gap-2">
                  <FileText className="h-4 w-4 shrink-0 text-primary" />
                  <span className="truncate font-medium">{selectedFile.name}</span>
                </div>
                <span className="shrink-0 text-muted-foreground">
                  {(selectedFile.size / 1024).toFixed(1)} KB
                </span>
              </div>
            )}

            <Button
              className="w-full"
              disabled={!selectedFile || uploadMut.isPending}
              onClick={() => uploadMut.mutate()}
            >
              {uploadMut.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {uploadMut.isPending ? "Uploading..." : "Generate Solution DOCX"}
            </Button>
          </CardContent>
        </Card>

        {/* Progress & Results Panel */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle>Processing Pipeline</CardTitle>
                <CardDescription>
                  {job ? `Job ${job.job_id} · ${job.filename}` : "Upload a document to begin"}
                </CardDescription>
              </div>
              {job?.status === "completed" && (
                <a href={api.getSolverDownloadUrl(job.job_id)}>
                  <Button size="sm">
                    <Download className="h-4 w-4" />
                    Download DOCX
                  </Button>
                </a>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-5">
            {!job ? (
              <div className="py-12 text-center text-xs text-muted-foreground">
                No active solver job. Select a PDF or DOCX on the left to start.
              </div>
            ) : (
              <>
                <div className="space-y-2">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium capitalize">
                      Status: {job.status} ({job.stage.replace(/_/g, " ")})
                    </span>
                    <span>{job.progress}%</span>
                  </div>
                  <Progress value={job.progress} />
                </div>

                <div className="grid gap-2 sm:grid-cols-5">
                  {STAGES.map((st, idx) => {
                    const activeIdx = STAGES.findIndex((s) => s.key === job.stage);
                    const done = job.status === "completed" || activeIdx > idx;
                    const current = job.status !== "completed" && job.status !== "failed" && activeIdx === idx;
                    return (
                      <div
                        key={st.key}
                        className={`rounded-lg border p-2.5 text-[11px] ${
                          done
                            ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
                            : current
                              ? "border-primary/40 bg-primary/10 text-primary"
                              : "text-muted-foreground"
                        }`}
                      >
                        <div className="flex items-center gap-1.5 font-medium">
                          {done ? (
                            <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                          ) : current ? (
                            <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" />
                          ) : null}
                          <span>{st.label}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {job.status === "failed" && (
                  <div className="flex items-start gap-2 rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{job.error || "An error occurred while solving the document."}</span>
                  </div>
                )}

                {job.answers.length > 0 && (
                  <div className="space-y-3 border-t pt-4">
                    <h4 className="text-xs font-semibold">
                      Generated Solutions ({job.answers.length})
                    </h4>
                    <div className="max-h-[420px] space-y-3 overflow-y-auto pr-1">
                      {job.answers.map((ans, idx) => (
                        <div key={idx} className="rounded-xl border p-4 text-xs">
                          <div className="mb-2 flex items-center justify-between gap-2">
                            <span className="font-semibold">
                              Question {String(ans.question_id ?? idx + 1)}
                            </span>
                            <Badge variant="outline">
                              {String(ans.type || (ans.code ? "coding" : "theory"))}
                            </Badge>
                          </div>
                          <p className="mb-2 text-muted-foreground">{String(ans.question || "")}</p>
                          {ans.error ? (
                            <p className="text-destructive">Error: {String(ans.error)}</p>
                          ) : ans.code ? (
                            <pre className="overflow-x-auto rounded-lg bg-muted p-3 text-[11px]">
                              <code>{String(ans.code)}</code>
                            </pre>
                          ) : (
                            <p className="whitespace-pre-wrap text-foreground">
                              {String(ans.answer || "")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
