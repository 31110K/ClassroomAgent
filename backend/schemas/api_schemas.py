"""Pydantic v2 request and response schemas for the ClassroomAgent FastAPI backend."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


AssignmentStatus = Literal["pending", "planned", "in_progress", "completed"]
PriorityLevel = Literal["low", "medium", "high"]


class StatusUpdateRequest(BaseModel):
    status: AssignmentStatus


class TaskToggleRequest(BaseModel):
    completed: bool


class AssignmentSummary(BaseModel):
    assignment_id: str
    course_id: Optional[str] = None
    course_name: str
    title: str
    description: Optional[str] = ""
    deadline: Optional[str] = ""
    classroom_link: Optional[str] = ""
    status: str = "pending"
    priority: Optional[str] = None
    risk_score: Optional[float] = None
    src: Optional[str] = None
    first_seen: Optional[str] = None
    last_updated: Optional[str] = None
    document_uploaded: bool = False
    has_report: bool = False
    has_plan: bool = False
    has_solution: bool = False
    is_overdue: bool = False


class PlanTaskOut(BaseModel):
    title: str
    description: str
    estimated_minutes: int
    priority: str
    category: str = "general"
    completed: bool = False


class PlanOut(BaseModel):
    plan_id: Optional[int] = None
    created_at: Optional[str] = None
    tasks: list[PlanTaskOut] = Field(default_factory=list)


class ResourceOut(BaseModel):
    title: str
    url: str = ""
    source_name: str = ""
    why_useful: str = ""


class ReportOut(BaseModel):
    report_id: Optional[int] = None
    created_at: Optional[str] = None
    topics: list[str] = Field(default_factory=list)
    resources: list[ResourceOut] = Field(default_factory=list)
    implementation_steps: list[str] = Field(default_factory=list)


class AssignmentDetailOut(AssignmentSummary):
    document_path: Optional[str] = None
    solution_docx_path: Optional[str] = None
    report: Optional[ReportOut] = None
    plan: Optional[PlanOut] = None


class DashboardStatsOut(BaseModel):
    total: int
    pending: int
    planned: int
    in_progress: int
    completed: int
    high_risk: int
    overdue: int
    uploaded_documents: int
    generated_solutions: int


class CourseDistributionOut(BaseModel):
    course_name: str
    total: int
    pending: int
    planned: int
    in_progress: int
    completed: int


class RecentReportItemOut(BaseModel):
    report_id: int
    assignment_id: str
    assignment_title: str
    course_name: str
    risk_score: Optional[float] = None
    priority: Optional[str] = None
    topics_count: int = 0
    resources_count: int = 0
    summary: str = ""
    created_at: str


class DashboardResponse(BaseModel):
    stats: DashboardStatsOut
    upcoming_deadlines: list[AssignmentSummary]
    recent_assignments: list[AssignmentSummary]
    high_risk_assignments: list[AssignmentSummary]
    course_distribution: list[CourseDistributionOut]
    recent_reports: list[RecentReportItemOut]
    demo_mode: bool = False


class CourseSummaryOut(BaseModel):
    course_id: str
    course_name: str
    total_assignments: int
    pending_count: int
    completed_count: int
    high_risk_count: int
    next_deadline: Optional[str] = None
    assignments: list[AssignmentSummary] = Field(default_factory=list)


class SyncResponse(BaseModel):
    courses_synced: int
    inserted: int
    updated: int
    unchanged: int
    calendar_supplemented: int


class WorkflowTriggerResponse(BaseModel):
    assignment_id: str
    action: str
    status: str
    message: str


class SolverJobOut(BaseModel):
    job_id: str
    assignment_id: Optional[str] = None
    filename: str
    status: str
    stage: str
    progress: int
    questions: list[dict[str, Any]] = Field(default_factory=list)
    answers: list[dict[str, Any]] = Field(default_factory=list)
    output_file: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str


class SettingsOut(BaseModel):
    demo_mode: bool
    db_path: str
    gemini_configured: bool
    gemini_model: str
    solver_model: str
    google_credentials_present: bool
    google_token_present: bool
    max_upload_size_mb: int
