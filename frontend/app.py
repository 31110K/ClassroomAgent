from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]

sys.path.append(str(ROOT_DIR))

import streamlit as st
from db import (
    get_courses,
    get_dashboard_stats,
    get_high_risk_assignments,
    get_assignments_by_course
)
from utils import format_datetime, truncate_text

st.set_page_config(
    page_title="ClassroomAgent",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Force Light Theme
st.markdown("""
<style>
    :root {
        --primary-color: #667eea;
        --secondary-color: #764ba2;
        --background-color: #ffffff;
        --text-color: #1a1a1a;
    }
    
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
    
    .header-gradient {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 30px;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 30px;
    }
    
    .stButton > button {
        background-color: #667eea !important;
        color: white !important;
        border-radius: 8px !important;
        border: none !important;
        font-weight: 600 !important;
    }
    
    .stButton > button:hover {
        background-color: #764ba2 !important;
    }
    
    .stContainer {
        background-color: #ffffff !important;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #1a1a1a !important;
    }
    
    p {
        color: #1a1a1a !important;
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
        for assignment in high_risk[:5]:
            with st.container(border=True):
                st.warning(
                    f"🔴 **{assignment['title'][:40]}**\n"
                    f"Risk: {assignment['risk_score']}/10"
                )
    else:
        st.success("✨ All assignments under control!")
    
    st.divider()
    st.caption("ClassroomAgent v1.0 | AI Course Manager")

# Main Header
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown("""
    <div style="text-align: center; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); 
    padding: 40px 20px; border-radius: 15px; color: white; margin-bottom: 30px;">
        <h1 style="margin: 0; font-size: 48px; font-weight: bold;">📚 ClassroomAgent</h1>
        <p style="margin: 15px 0 0 0; font-size: 16px; opacity: 0.9;">
            Intelligent Course & Assignment Management System
        </p>
    </div>
    """, unsafe_allow_html=True)

# Quick Stats
st.markdown("### 📈 Quick Overview")
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("📊 Total", stats["total"])
with col2:
    st.metric("✅ Done", stats["completed"])
with col3:
    st.metric("⚙️ Active", stats["in_progress"])
with col4:
    st.metric("🟡 Plan", stats["planned"])
with col5:
    st.metric("⏳ Wait", stats["pending"])

st.markdown("---")

# Courses Section
st.markdown("## 📖 Your Courses")
st.markdown("*Click any course to view its assignments*")

courses = get_courses()

if not courses:
    st.info("📋 No active courses found.")
    st.stop()

# Display courses in card grid
cols_per_row = 3
for i in range(0, len(courses), cols_per_row):
    cols = st.columns(cols_per_row, gap="large")
    
    for j, col in enumerate(cols):
        if i + j < len(courses):
            course_name = courses[i + j]
            assignments = get_assignments_by_course(course_name)
            
            with col:
                with st.container(border=True):
                    # Course Title
                    st.markdown(f"### 📘 {course_name}")
                    
                    # Stats
                    total = len(assignments)
                    completed = len([a for a in assignments if a["status"] == "completed"])
                    pending = len([a for a in assignments if a["status"] == "pending"])
                    in_progress = len([a for a in assignments if a["status"] == "in_progress"])
                    
                    # Metrics
                    col_a, col_b, col_c = st.columns(3)
                    with col_a:
                        st.metric("Total", total)
                    with col_b:
                        st.metric("Done", completed)
                    with col_c:
                        st.metric("Active", in_progress)
                    
                    # Progress Bar
                    if total > 0:
                        progress = completed / total
                        st.progress(progress)
                        st.caption(f"Progress: {int(progress * 100)}%")
                    else:
                        st.caption("No assignments")
                    
                    # Spacer to push footer down
                    st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
                    
                    st.divider()
                    
                    # Next deadline footer
                    pending_assignments = [a for a in assignments if a["status"] != "completed"]
                    if pending_assignments:
                        try:
                            next_deadline = min(pending_assignments, key=lambda x: x["deadline"])
                            deadline_text = format_datetime(next_deadline['deadline'])
                            assignment_text = truncate_text(next_deadline['title'], 25)
                            st.markdown(f"⏰ **Next:** {deadline_text} · {assignment_text}")
                        except:
                            st.markdown("⏰ **Next:** —")
                    else:
                        st.markdown("⏰ **Next:** —")
                    
                    st.divider()
                    
                    # View button - fixed at bottom
                    if st.button(
                        "📋 View Assignments",
                        key=f"course_{course_name}",
                        use_container_width=True
                    ):
                        st.session_state["selected_course"] = course_name
                        st.switch_page("pages/2_Courses.py")

st.markdown("---")
st.caption("💡 Click on any course card to explore assignments and planning details")