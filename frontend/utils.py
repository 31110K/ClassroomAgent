"""Utility functions for the ClassroomAgent frontend"""
from datetime import datetime
import pandas as pd


def format_datetime(date_str):
    """
    Convert ISO format datetime string to readable format.
    Input: "2024-03-26T18:28:00Z" or "2024-03-26 18:28:00"
    Output: "2024-03-26 18:28"
    """
    if not date_str:
        return "N/A"
    
    try:
        # Handle ISO format with Z
        if isinstance(date_str, str):
            if date_str.endswith('Z'):
                date_str = date_str[:-1]
            
            # Parse the datetime
            if 'T' in date_str:
                dt = datetime.fromisoformat(date_str)
            else:
                dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            
            # Return formatted as YYYY-MM-DD HH:MM
            return dt.strftime("%Y-%m-%d %H:%M")
    except Exception as e:
        return str(date_str)
    
    return date_str


def truncate_text(text, length=50):
    """Truncate text to a specific length with ellipsis"""
    if not text:
        return ""
    if len(text) > length:
        return text[:length] + "..."
    return text


def get_status_emoji(status):
    """Get emoji for status"""
    status_map = {
        "pending": "🔴",
        "planned": "🟡",
        "in_progress": "🔵",
        "completed": "🟢"
    }
    return status_map.get(status, "⚪")


def format_assignments_for_table(assignments):
    """
    Format assignments list into a clean table format
    Returns a pandas DataFrame for minimal, information-focused display
    """
    if not assignments:
        return None
    
    data = []
    for a in assignments:
        data.append({
            "Status": get_status_emoji(a["status"]),
            "Title": truncate_text(a["title"], 40),
            "Priority": a["priority"],
            "Risk": a["risk_score"],
            "Deadline": format_datetime(a["deadline"]),
            "Course": a.get("course_name", "—")
        })
    
    return pd.DataFrame(data)
