from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "frontend"))

import streamlit as st
from db import (
    get_dashboard_stats,
    get_high_risk_assignments,
    get_courses,
    get_assignments_by_course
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
    
    h1, h2, h3, h4, h5, h6 {
        color: #1a1a1a !important;
    }
    
    p {
        color: #1a1a1a !important;
    }
    
    .stButton > button {
        background-color: #667eea !important;
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div style="text-align: center; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); 
padding: 30px; border-radius: 15px; color: white; margin-bottom: 30px;">
    <h1 style="margin: 0; font-size: 42px;">📊 Dashboard</h1>
    <p style="margin: 10px 0 0 0; opacity: 0.9;">Complete overview of all assignments</p>
</div>
""", unsafe_allow_html=True)

# Get stats
stats = get_dashboard_stats()

# Main Metrics
st.markdown("## 📈 Overall Statistics")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("📚 Total", stats["total"])
with col2:
    st.metric("🟡 Planned", stats["planned"])
with col3:
    st.metric("⏳ Pending", stats["pending"])
with col4:
    st.metric("⚙️ In Progress", stats["in_progress"])
with col5:
    st.metric("✅ Completed", stats["completed"])

st.divider()

# High Risk Section
st.markdown("## ⚠️ High Risk Assignments")

high_risk = get_high_risk_assignments()

if not high_risk:
    st.success("✨ No high risk assignments! All assignments are under control.")
else:
    # Display high risk assignments
    for assignment in high_risk:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
            
            with col1:
                st.markdown(f"### 🔴 {assignment['title']}")
            with col2:
                st.metric("Risk", assignment['risk_score'])
            with col3:
                st.markdown(f"**Priority:** {assignment['priority']}")
            with col4:
                st.markdown(f"**Status:** {assignment['status'].title()}")

st.divider()

# Course Summary Section
st.markdown("## 📖 Course Overview")

courses = get_courses()

if courses:
    # Display stats for each course
    for course_name in courses:
        assignments = get_assignments_by_course(course_name)
        
        total = len(assignments)
        completed = len([a for a in assignments if a["status"] == "completed"])
        pending = len([a for a in assignments if a["status"] == "pending"])
        in_progress = len([a for a in assignments if a["status"] == "in_progress"])
        
        with st.container(border=True):
            col1, col2 = st.columns([2, 3])
            
            with col1:
                st.markdown(f"### 📘 {course_name}")
                col_a, col_b, col_c, col_d = st.columns(4)
                with col_a:
                    st.metric("Total", total)
                with col_b:
                    st.metric("Done", completed)
                with col_c:
                    st.metric("Active", in_progress)
                with col_d:
                    st.metric("Pending", pending)
            
            with col2:
                if total > 0:
                    progress = completed / total
                    st.progress(progress)
                    st.caption(f"Progress: {int(progress * 100)}% Complete")
else:
    st.info("No courses available yet.")

st.divider()
st.caption("💡 Click on any course in the home page to view detailed assignments and planning")