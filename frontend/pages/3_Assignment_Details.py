
import streamlit as st

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOLVER_DIR = PROJECT_ROOT / "frontend" / "solver"

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "frontend"))
sys.path.insert(0, str(SOLVER_DIR))


from db import (
    get_assignment,
    get_report,
    get_plan,
    update_status,
    save_document,
    get_document_path,
    save_solution,
    get_solution_path,
    get_dashboard_stats,
    get_high_risk_assignments
)
from utils import format_datetime, truncate_text

st.set_page_config(layout="wide")

# Force Light Theme
st.markdown("""
<style>
    body, .main {
        background-color: #ffffff !important;
        color: #1a1a1a !important;
    }
    
    .stApp {
        background-color: #ffffff !important;
    }
    
    [data-testid="stAppViewContainer"] {
        background-color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] {
        background-color: #f8f9fa !important;
    }
    
    [data-testid="stMetric"] {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        border-left: 4px solid #667eea;
    }
    
    .status-pending {
        background-color: #ffebee;
        padding: 10px;
        border-radius: 5px;
        color: #c62828;
    }
    .status-planned {
        background-color: #fff3e0;
        padding: 10px;
        border-radius: 5px;
        color: #e65100;
    }
    .status-inprogress {
        background-color: #e3f2fd;
        padding: 10px;
        border-radius: 5px;
        color: #1565c0;
    }
    .status-completed {
        background-color: #e8f5e9;
        padding: 10px;
        border-radius: 5px;
        color: #2e7d32;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #1a1a1a !important;
    }
    
    p {
        color: #1a1a1a !important;
    }
    
    .stButton > button {
        background-color: #667eea !important;
        color: white !important;
        border-radius: 8px !important;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar Dashboard
with st.sidebar:
    st.markdown("### 📊 Dashboard Summary")
    stats = get_dashboard_stats()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("📚 Total", stats["total"], delta=None)
        st.metric("🟡 Planned", stats["planned"], delta=None)
    with col2:
        st.metric("⏳ Pending", stats["pending"], delta=None)
        st.metric("⚙️ Progress", stats["in_progress"], delta=None)
    
    st.metric("✅ Completed", stats["completed"], delta=None)
    
    st.divider()
    
    st.markdown("### ⚠️ High Risk Alerts")
    high_risk = get_high_risk_assignments()
    if high_risk:
        for assignment in high_risk[:3]:
            with st.container(border=True):
                st.warning(f"🔴 {assignment['title'][:35]}...")
                st.caption(f"Risk: {assignment['risk_score']}")
    else:
        st.success("✨ All clear!")

# Validation
if "assignment_id" not in st.session_state:
    st.warning("📋 Open an assignment from Courses.")
    st.stop()

assignment_id = st.session_state["assignment_id"]
assignment = get_assignment(assignment_id)

if assignment is None:
    st.error("❌ Assignment not found.")
    st.stop()

# ===========================
# HEADER & NAVIGATION
# ===========================

col1, col2, col3 = st.columns([1, 3, 1])
with col1:
    if st.button("← Back to Course", use_container_width=True, key="back_button"):
        st.switch_page("pages/2_Courses.py")
with col2:
    st.markdown(f"### 📘 {assignment['course_name']}")
with col3:
    st.empty()

st.markdown("---")

# ===========================
# TITLE & KEY METRICS
# ===========================

col1, col2 = st.columns([3, 1])
with col1:
    st.markdown(f"# {assignment['title']}")
with col2:
    status = assignment["status"]
    if status == "pending":
        st.markdown('<div class="status-pending">🔴 PENDING</div>', unsafe_allow_html=True)
    elif status == "planned":
        st.markdown('<div class="status-planned">🟡 PLANNED</div>', unsafe_allow_html=True)
    elif status == "in_progress":
        st.markdown('<div class="status-inprogress">🔵 IN PROGRESS</div>', unsafe_allow_html=True)
    elif status == "completed":
        st.markdown('<div class="status-completed">🟢 COMPLETED</div>', unsafe_allow_html=True)

# Key Information
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("🎯 Priority", assignment["priority"])
with col2:
    st.metric("⚠️ Risk Level", f"{assignment['risk_score']}/10")
with col3:
    st.metric("📅 Deadline", format_datetime(assignment["deadline"]))
with col4:
    st.metric("📚 Course", assignment["course_name"])

st.divider()

# ===========================
# ASSIGNMENT DESCRIPTION
# ===========================

st.markdown("## 📝 Assignment Description")
with st.container(border=True):
    st.write(assignment["description"])

st.divider()

# ===========================
# RESEARCH REPORT
# ===========================

st.markdown("## 📊 Research Report")

report = get_report(assignment_id)

if report:
    data = report["report_json"]
    
    # Topics
    with st.container(border=True):
        st.markdown("### 🔍 Research Topics")
        topics = data.get("topics", [])
        if topics:
            cols = st.columns(2)
            for idx, topic in enumerate(topics):
                with cols[idx % 2]:
                    st.markdown(f"• {topic}")
        else:
            st.caption("No topics listed")
    
    # Resources
    with st.container(border=True):
        st.markdown("### 📚 Recommended Resources")
        resources = data.get("resources", [])
        if resources:
            for idx, resource in enumerate(resources, 1):
                if isinstance(resource, dict):
                    title = resource.get('title', 'Resource')
                    st.markdown(f"**{idx}. {title}**")
                else:
                    st.markdown(f"**{idx}. {resource}**")
        else:
            st.caption("No resources listed")
    
    # Implementation Steps
    with st.container(border=True):
        st.markdown("### ⚙️ Implementation Steps")
        steps = data.get("implementation_steps", [])
        if steps:
            for idx, step in enumerate(steps, 1):
                st.markdown(f"**Step {idx}:** {step}")
        else:
            st.caption("No implementation steps listed")

else:
    st.info("📋 No report generated yet.")

st.divider()

# ===========================
# EXECUTION PLAN
# ===========================

st.markdown("## 🎯 Execution Plan")

plan = get_plan(assignment_id)

if plan:
    tasks = plan["plan_json"].get("tasks", [])
    
    if tasks:
        # Summary
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📌 Total Tasks", len(tasks))
        
        with col2:
            total_minutes = sum(t.get('estimated_minutes', 0) for t in tasks)
            hours = total_minutes // 60
            mins = total_minutes % 60
            st.metric("⏱️ Total Time", f"{hours}h {mins}m")
        
        with col3:
            high_priority = len([t for t in tasks if t.get('priority') == 'High'])
            st.metric("🔴 High Priority", high_priority)
        
        st.divider()
        
        # Task Expanders
        for idx, task in enumerate(tasks, 1):
            priority = task.get('priority', 'Medium')
            emoji = "🔴" if priority == "High" else "🟡" if priority == "Medium" else "🟢"
            
            with st.expander(
                f"{emoji} Task {idx}: {task['title']} ({task.get('estimated_minutes', 0)} min)",
                expanded=False
            ):
                st.write(task.get('description', 'No description available'))
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Priority", priority)
                with col2:
                    st.metric("Time (mins)", task.get('estimated_minutes', 0))
                with col3:
                    st.metric("Category", task.get('category', 'General'))
    else:
        st.info("No tasks in the plan yet.")

else:
    st.info("📋 No execution plan generated yet.")

st.divider()

# ===========================
# STATUS UPDATE BUTTONS
# ===========================

st.markdown("## 🔄 Update Assignment Status")

col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("🟡 Mark Planned", use_container_width=True, key="btn_planned"):
        try:
            update_status(assignment_id, "planned")
            st.success("✅ Status updated to Planned!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error updating status: {str(e)}")

with col2:
    if st.button("🔵 Mark In Progress", use_container_width=True, key="btn_progress"):
        try:
            update_status(assignment_id, "in_progress")
            st.success("✅ Status updated to In Progress!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error updating status: {str(e)}")

with col3:
    if st.button("🟢 Mark Completed", use_container_width=True, key="btn_completed"):
        try:
            update_status(assignment_id, "completed")
            st.success("✅ Status updated to Completed!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error updating status: {str(e)}")

with col4:
    if st.button("↩️ Mark Pending", use_container_width=True, key="btn_pending"):
        try:
            update_status(assignment_id, "pending")
            st.success("✅ Status updated to Pending!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error updating status: {str(e)}")

st.divider()

# ===========================
# ASSIGNMENT SOLUTION WORKFLOW
# ===========================

st.markdown("## Assignment Solution")

document_path = get_document_path(
    assignment_id
)

solution_path = get_solution_path(
    assignment_id
)

with st.container(border=True):
    st.markdown("**Upload assignment document (PDF or DOCX)**")
    
    uploaded_file = st.file_uploader(
        "Choose file",
        type=["pdf", "docx"],
        label_visibility="collapsed",
        key="file_uploader"
    )

    if uploaded_file is not None:
        try:
            upload_dir = (
                PROJECT_ROOT
                / "uploads"
                / str(assignment_id)
            )

            upload_dir.mkdir(
                parents=True,
                exist_ok=True
            )
            
            file_path = upload_dir / uploaded_file.name
            
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            save_document(
                assignment_id,
                str(file_path)
            )

            document_path = str(file_path)
            
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.success(f"Uploaded: {uploaded_file.name}")
            with col2:
                file_size_kb = uploaded_file.size / 1024
                st.caption(f"{file_size_kb:.1f} KB")
            with col3:
                st.caption(f"Type: {uploaded_file.type}")
        
        except Exception as e:
            st.error(f"Upload failed: {str(e)}")
    else:
        if document_path:
            st.success(
                f"Uploaded document: {Path(document_path).name}"
            )
        else:
            st.caption("No file selected yet. Click above to upload.")

    st.divider()

    generate_disabled = document_path is None

    if st.button(
        "Generate Solution",
        use_container_width=True,
        disabled=generate_disabled,
        key="generate_solution_button"
    ):
        try:
            from graph import solver_graph

            with st.spinner("Generating solution..."):
                result = solver_graph.invoke(
                    {
                        "file_path": document_path,
                        "metadata": {
                            "assignment_id": assignment_id,
                            "course": assignment["course_name"],
                            "assignment_title": assignment["title"],
                            "source_file": document_path
                        }
                    }
                )

            solution_path = result["output_file"]

            save_solution(
                assignment_id,
                solution_path
            )

            st.success("Solution generated successfully.")
            st.rerun()

        except Exception as e:
            st.error(f"Solution generation failed: {str(e)}")

    if generate_disabled:
        st.caption(
            "Upload an assignment document before generating a solution."
        )

    if solution_path:
        solution_file = Path(solution_path)

        if solution_file.exists():
            with open(solution_file, "rb") as f:
                st.download_button(
                    "Download Solution",
                    data=f,
                    file_name=solution_file.name,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    ),
                    use_container_width=True,
                    key="download_solution_button"
                )
        else:
            st.warning(
                "A solution is saved in the database, but the file is missing."
            )

st.divider()
st.caption("💡 Pro Tip: Always update your assignment status for better progress tracking and planning")
