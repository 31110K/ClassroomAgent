from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "frontend"))

import streamlit as st
from db import (
    get_courses,
    get_assignments_by_course,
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
    
    .assignment-card {
        border-radius: 12px;
        padding: 20px;
        background: white;
        border-left: 5px solid #667eea;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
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

# Main Content
courses = get_courses()

if not courses:
    st.warning("No active courses found.")
    st.stop()

# Course Selector or use session state
if "selected_course" in st.session_state:
    selected_course = st.session_state["selected_course"]
    del st.session_state["selected_course"]
else:
    selected_course = st.selectbox(
        "Select Course",
        courses,
        key="course_select"
    )

# Header with navigation
col1, col2, col3 = st.columns([1, 3, 1])
with col1:
    if st.button("← Back Home", use_container_width=True):
        st.switch_page("app.py")
with col2:
    st.markdown(f"# 📘 {selected_course}")
with col3:
    st.empty()

st.markdown("---")

# Get assignments
assignments = get_assignments_by_course(selected_course)

if not assignments:
    st.info("📋 No assignments in this course yet.")
    st.stop()

# Filter section
col1, col2, col3, col4 = st.columns([2, 2, 1.5, 1])
with col1:
    filter_status = st.multiselect(
        "Filter by Status",
        ["Pending", "Planned", "In Progress", "Completed"],
        default=["Pending", "Planned", "In Progress"],
        key="status_filter"
    )
with col4:
    view_mode = st.selectbox("View", ["Cards", "Table"], key="view_mode")

# Apply filter
filtered_assignments = []
for assignment in assignments:
    status_map = {
        "pending": "Pending",
        "planned": "Planned",
        "in_progress": "In Progress",
        "completed": "Completed"
    }
    if status_map.get(assignment["status"]) in filter_status:
        filtered_assignments.append(assignment)

st.caption(f"**{len(filtered_assignments)}** assignments")
st.divider()

# Display assignments
if not filtered_assignments:
    st.info("No assignments match the selected filters.")
else:
    if view_mode == "Table":
        # Minimal table view
        import pandas as pd
        from utils import format_assignments_for_table, get_status_emoji
        
        table_data = []
        for assignment in filtered_assignments:
            table_data.append({
                "Status": get_status_emoji(assignment["status"]),
                "Title": assignment["title"],
                "Priority": assignment["priority"],
                "Risk": f"{assignment['risk_score']}/10",
                "Deadline": format_datetime(assignment["deadline"]),
                "Action": "View"
            })
        
        df = pd.DataFrame(table_data)
        
        # Display table
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=400
        )
        
        st.caption("💡 Click on any assignment card below for full details")
        st.divider()
        
        # Show clickable cards below table
        for assignment in filtered_assignments:
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.markdown(f"**{assignment['title']}**")
            with col2:
                st.caption(format_datetime(assignment["deadline"]))
            with col3:
                if st.button("View", key=f"view_{assignment['assignment_id']}", use_container_width=True):
                    st.session_state["assignment_id"] = assignment["assignment_id"]
                    st.switch_page("pages/3_Assignment_Details.py")
    else:
        # Card view
        for assignment in filtered_assignments:
            with st.container(border=True):
                
                # Row 1: Title and Status Badge
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"### {assignment['title']}")
                with col2:
                    status = assignment["status"]
                    if status == "pending":
                        st.error("🔴 Pending")
                    elif status == "planned":
                        st.warning("🟡 Planned")
                    elif status == "in_progress":
                        st.info("🔵 In Progress")
                    elif status == "completed":
                        st.success("🟢 Completed")
                
                # Row 2: Key Information
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Priority", assignment["priority"])
                with col2:
                    st.metric("Risk", assignment["risk_score"])
                with col3:
                    st.metric("Deadline", format_datetime(assignment["deadline"]))
                with col4:
                    st.metric("Status", assignment["status"].title())
                
                # Row 3: Description
                st.markdown("**Description:**")
                desc = assignment['description']
                st.caption(truncate_text(desc, 250))
                
                # Row 4: Action Button
                if st.button(
                    "📖 View Full Details",
                    key=f"assign_{assignment['assignment_id']}",
                    use_container_width=True
                ):
                    st.session_state["assignment_id"] = assignment["assignment_id"]
                    st.switch_page("pages/3_Assignment_Details.py")
                
                st.divider()

st.markdown("---")
st.caption("Click on any assignment to view full details, research report, and execution plan")