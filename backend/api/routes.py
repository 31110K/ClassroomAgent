"""FastAPI REST API routes for ClassroomAgent."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from backend.agents.assignment_sync import sync_assignments
from backend.repositories.assignment_repo import (
    create_solver_job,
    get_assignment_detail,
    get_dashboard_data,
    get_solver_job,
    list_assignments,
    list_courses_summary,
    list_reports,
    toggle_plan_task,
    update_assignment_status,
)
from backend.schemas.api_schemas import (
    AssignmentDetailOut,
    AssignmentSummary,
    CourseSummaryOut,
    DashboardResponse,
    RecentReportItemOut,
    SettingsOut,
    SolverJobOut,
    StatusUpdateRequest,
    SyncResponse,
    TaskToggleRequest,
    WorkflowTriggerResponse,
)
from backend.services.google_auth import GoogleAPIError, GoogleAuthError
from backend.services.workflow_service import submit_academic_workflow, submit_solver_job
from backend.solver.file_manager import FileValidationError, save_uploaded_file
from config import (
    CREDENTIALS_PATH,
    GEMINI_MODEL,
    GOOGLE_API_KEY,
    MAX_UPLOAD_SIZE_MB,
    SOLVER_GEMINI_MODEL,
    TOKEN_PATH,
    get_active_db_path,
    is_demo_mode,
)
from database.save_document import save_document
from demo_mode import seed_demo_database

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["ClassroomAgent"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard() -> dict:
    if is_demo_mode():
        seed_demo_database()
    return get_dashboard_data(demo_mode=is_demo_mode())


@router.get("/assignments", response_model=list[AssignmentSummary])
def get_assignments(
    search: Optional[str] = Query(default=None),
    course: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    sort_by: str = Query(default="deadline"),
) -> list[dict]:
    if is_demo_mode():
        seed_demo_database()
    return list_assignments(
        search=search,
        course=course,
        status=status,
        priority=priority,
        sort_by=sort_by,
    )


@router.get("/assignments/{assignment_id}", response_model=AssignmentDetailOut)
def get_assignment(assignment_id: str) -> dict:
    detail = get_assignment_detail(assignment_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    return detail


@router.patch("/assignments/{assignment_id}/status", response_model=AssignmentDetailOut)
def patch_assignment_status(assignment_id: str, payload: StatusUpdateRequest) -> dict:
    updated = update_assignment_status(assignment_id, payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    detail = get_assignment_detail(assignment_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    return detail


@router.patch(
    "/assignments/{assignment_id}/plan/tasks/{task_index}",
    response_model=AssignmentDetailOut,
)
def patch_plan_task(
    assignment_id: str,
    task_index: int,
    payload: TaskToggleRequest,
) -> dict:
    try:
        detail = toggle_plan_task(assignment_id, task_index, payload.completed)
    except IndexError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not detail:
        raise HTTPException(status_code=404, detail="Assignment or study plan not found.")
    return detail


@router.get("/courses", response_model=list[CourseSummaryOut])
def get_courses() -> list[dict]:
    if is_demo_mode():
        seed_demo_database()
    return list_courses_summary()


@router.post("/sync", response_model=SyncResponse)
def trigger_sync() -> dict:
    if is_demo_mode():
        seed_demo_database(force=True)
        return {
            "courses_synced": 3,
            "inserted": 0,
            "updated": 0,
            "unchanged": 4,
            "calendar_supplemented": 0,
        }
    try:
        return sync_assignments()
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GoogleAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/assignments/{assignment_id}/analyze", response_model=WorkflowTriggerResponse)
def analyze_assignment(assignment_id: str, background_tasks: BackgroundTasks) -> dict:
    if not get_assignment_detail(assignment_id):
        raise HTTPException(status_code=404, detail="Assignment not found.")
    if not GOOGLE_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY is not configured. Add it to .env to run AI analysis.",
        )
    background_tasks.add_task(submit_academic_workflow, assignment_id, "analyze")
    return {
        "assignment_id": assignment_id,
        "action": "analyze",
        "status": "queued",
        "message": "Risk analysis started in background.",
    }


@router.post("/assignments/{assignment_id}/plan", response_model=WorkflowTriggerResponse)
def plan_assignment(assignment_id: str, background_tasks: BackgroundTasks) -> dict:
    if not get_assignment_detail(assignment_id):
        raise HTTPException(status_code=404, detail="Assignment not found.")
    if not GOOGLE_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY is not configured. Add it to .env to generate a plan.",
        )
    background_tasks.add_task(submit_academic_workflow, assignment_id, "full")
    return {
        "assignment_id": assignment_id,
        "action": "plan",
        "status": "queued",
        "message": "Research & study plan generation started in background.",
    }


@router.post("/assignments/{assignment_id}/execute", response_model=WorkflowTriggerResponse)
def execute_assignment(assignment_id: str, background_tasks: BackgroundTasks) -> dict:
    if not get_assignment_detail(assignment_id):
        raise HTTPException(status_code=404, detail="Assignment not found.")
    background_tasks.add_task(submit_academic_workflow, assignment_id, "execute")
    return {
        "assignment_id": assignment_id,
        "action": "execute",
        "status": "queued",
        "message": "Execution persistence started.",
    }


@router.get("/assignments/{assignment_id}/reports", response_model=list[RecentReportItemOut])
def get_assignment_reports(assignment_id: str) -> list[dict]:
    if not get_assignment_detail(assignment_id):
        raise HTTPException(status_code=404, detail="Assignment not found.")
    return list_reports(assignment_id=assignment_id)


@router.get("/reports", response_model=list[RecentReportItemOut])
def get_all_reports() -> list[dict]:
    if is_demo_mode():
        seed_demo_database()
    return list_reports()


@router.post("/solver/upload", response_model=SolverJobOut)
async def upload_for_solver(
    file: UploadFile = File(...),
    assignment_id: Optional[str] = Form(default=None),
) -> dict:
    data = await file.read()
    target_id = assignment_id or f"standalone_{uuid.uuid4().hex[:8]}"
    try:
        saved_path = save_uploaded_file(target_id, file.filename or "document.pdf", data)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    assignment_title = Path(file.filename or "Assignment").stem
    course_name = "Standalone Upload"
    if assignment_id:
        detail = get_assignment_detail(assignment_id)
        if detail:
            assignment_title = detail["title"]
            course_name = detail["course_name"]
            save_document(
                assignment_id,
                str(saved_path),
                original_filename=file.filename or saved_path.name,
            )

    job_id = uuid.uuid4().hex[:12]
    job = create_solver_job(
        job_id=job_id,
        filename=file.filename or saved_path.name,
        file_path=str(saved_path),
        assignment_id=assignment_id,
    )

    submit_solver_job(
        job_id=job_id,
        file_path=str(saved_path),
        metadata={
            "assignment_id": assignment_id or job_id,
            "course": course_name,
            "assignment_title": assignment_title,
            "source_file": str(saved_path),
        },
    )
    return job


@router.get("/solver/jobs/{job_id}", response_model=SolverJobOut)
def get_solver_job_status(job_id: str) -> dict:
    job = get_solver_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Solver job not found.")
    return job


@router.get("/solver/jobs/{job_id}/download")
def download_solver_docx(job_id: str):
    job = get_solver_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Solver job not found.")
    if job["status"] != "completed" or not job.get("output_file"):
        raise HTTPException(status_code=409, detail="Solution DOCX is not ready yet.")
    out_path = Path(job["output_file"])
    if not out_path.exists():
        raise HTTPException(status_code=404, detail="Generated DOCX file is missing on disk.")
    return FileResponse(
        path=str(out_path),
        filename=out_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@router.get("/settings", response_model=SettingsOut)
def get_settings() -> dict:
    return {
        "demo_mode": is_demo_mode(),
        "db_path": str(get_active_db_path()),
        "gemini_configured": bool(GOOGLE_API_KEY),
        "gemini_model": GEMINI_MODEL,
        "solver_model": SOLVER_GEMINI_MODEL,
        "google_credentials_present": CREDENTIALS_PATH.exists(),
        "google_token_present": TOKEN_PATH.exists(),
        "max_upload_size_mb": MAX_UPLOAD_SIZE_MB,
    }


@router.post("/settings/demo-seed")
def seed_demo() -> dict[str, str]:
    path = seed_demo_database(force=True)
    return {"status": "ok", "demo_db_path": str(path)}
