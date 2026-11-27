export type AssignmentStatus = "pending" | "planned" | "in_progress" | "completed";
export type PriorityLevel = "low" | "medium" | "high";

export interface AssignmentSummary {
  assignment_id: string;
  course_id?: string;
  course_name: string;
  title: string;
  description: string;
  deadline: string;
  classroom_link: string;
  status: AssignmentStatus | string;
  priority: PriorityLevel | string | null;
  risk_score: number | null;
  src: string;
  first_seen: string;
  last_updated: string;
  document_uploaded: boolean;
  has_report: boolean;
  has_plan: boolean;
  has_solution: boolean;
  is_overdue: boolean;
}

export interface PlanTask {
  title: string;
  description: string;
  estimated_minutes: number;
  priority: string;
  category: string;
  completed: boolean;
}

export interface PlanOut {
  plan_id?: number;
  created_at?: string;
  tasks: PlanTask[];
}

export interface ResourceOut {
  title: string;
  url: string;
  source_name: string;
  why_useful: string;
}

export interface ReportOut {
  report_id?: number;
  created_at?: string;
  topics: string[];
  resources: ResourceOut[];
  implementation_steps: string[];
}

export interface AssignmentDetail extends AssignmentSummary {
  document_path?: string | null;
  solution_docx_path?: string | null;
  report?: ReportOut | null;
  plan?: PlanOut | null;
}

export interface DashboardStats {
  total: number;
  pending: number;
  planned: number;
  in_progress: number;
  completed: number;
  high_risk: number;
  overdue: number;
  uploaded_documents: number;
  generated_solutions: number;
}

export interface CourseDistribution {
  course_name: string;
  total: number;
  pending: number;
  planned: number;
  in_progress: number;
  completed: number;
}

export interface RecentReportItem {
  report_id: number;
  assignment_id: string;
  assignment_title: string;
  course_name: string;
  risk_score: number | null;
  priority: string | null;
  topics_count: number;
  resources_count: number;
  summary: string;
  created_at: string;
}

export interface DashboardResponse {
  stats: DashboardStats;
  upcoming_deadlines: AssignmentSummary[];
  recent_assignments: AssignmentSummary[];
  high_risk_assignments: AssignmentSummary[];
  course_distribution: CourseDistribution[];
  recent_reports: RecentReportItem[];
  demo_mode: boolean;
}

export interface CourseSummary {
  course_id: string;
  course_name: string;
  total_assignments: number;
  pending_count: number;
  completed_count: number;
  high_risk_count: number;
  next_deadline: string | null;
  assignments: AssignmentSummary[];
}

export interface SyncResponse {
  courses_synced: number;
  inserted: number;
  updated: number;
  unchanged: number;
  calendar_supplemented: number;
}

export interface WorkflowTriggerResponse {
  assignment_id: string;
  action: string;
  status: string;
  message: string;
}

export interface SolverJob {
  job_id: string;
  assignment_id: string | null;
  filename: string;
  status: "queued" | "running" | "completed" | "failed";
  stage: string;
  progress: number;
  questions: Array<{ question_id: string; question: string; type: string }>;
  answers: Array<Record<string, unknown>>;
  output_file: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface SettingsResponse {
  demo_mode: boolean;
  db_path: string;
  gemini_configured: boolean;
  gemini_model: string;
  solver_model: string;
  google_credentials_present: boolean;
  google_token_present: boolean;
  max_upload_size_mb: number;
}
