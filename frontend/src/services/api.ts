import type {
  AssignmentDetail,
  AssignmentSummary,
  CourseSummary,
  DashboardResponse,
  RecentReportItem,
  SettingsResponse,
  SolverJob,
  SyncResponse,
  WorkflowTriggerResponse,
} from "@/types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) message = String(err.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDashboard: () => request<DashboardResponse>("/api/dashboard"),

  getAssignments: (params?: {
    search?: string;
    course?: string;
    status?: string;
    priority?: string;
    sort_by?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.course) qs.set("course", params.course);
    if (params?.status) qs.set("status", params.status);
    if (params?.priority) qs.set("priority", params.priority);
    if (params?.sort_by) qs.set("sort_by", params.sort_by);
    const query = qs.toString();
    return request<AssignmentSummary[]>(`/api/assignments${query ? `?${query}` : ""}`);
  },

  getAssignment: (id: string) => request<AssignmentDetail>(`/api/assignments/${id}`),

  updateAssignmentStatus: (id: string, status: string) =>
    request<AssignmentDetail>(`/api/assignments/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  togglePlanTask: (assignmentId: string, taskIndex: number, completed: boolean) =>
    request<AssignmentDetail>(`/api/assignments/${assignmentId}/plan/tasks/${taskIndex}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    }),

  analyzeAssignment: (id: string) =>
    request<WorkflowTriggerResponse>(`/api/assignments/${id}/analyze`, { method: "POST" }),

  planAssignment: (id: string) =>
    request<WorkflowTriggerResponse>(`/api/assignments/${id}/plan`, { method: "POST" }),

  executeAssignment: (id: string) =>
    request<WorkflowTriggerResponse>(`/api/assignments/${id}/execute`, { method: "POST" }),

  getCourses: () => request<CourseSummary[]>("/api/courses"),

  syncCourses: () => request<SyncResponse>("/api/sync", { method: "POST" }),

  getReports: () => request<RecentReportItem[]>("/api/reports"),

  uploadForSolver: (file: File, assignmentId?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (assignmentId) form.append("assignment_id", assignmentId);
    return request<SolverJob>("/api/solver/upload", {
      method: "POST",
      body: form,
    });
  },

  getSolverJob: (jobId: string) => request<SolverJob>(`/api/solver/jobs/${jobId}`),

  getSolverDownloadUrl: (jobId: string) => `${API_BASE}/api/solver/jobs/${jobId}/download`,

  getSettings: () => request<SettingsResponse>("/api/settings"),

  seedDemoData: () =>
    request<{ status: string; demo_db_path: string }>("/api/settings/demo-seed", {
      method: "POST",
    }),
};
