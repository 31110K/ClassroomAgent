import sqlite3
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT_DIR))

from database.save_document import save_document
from database.get_document import get_document_path
from database.save_solution import save_solution
from database.get_solution import get_solution_path

DB_PATH = ROOT_DIR / "database" / "assignments.db"

def get_connection():

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    return conn

# =====================================================
# COURSES
# =====================================================

def get_courses():

    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            course_name,
            MAX(first_seen) as latest_posted
        FROM assignments
        WHERE status IN (
            'pending',
            'planned',
            'in_progress'
        )
        GROUP BY course_name
        ORDER BY latest_posted DESC
        """
    ).fetchall()

    conn.close()

    return [
        row["course_name"]
        for row in rows
    ]


# =====================================================
# ASSIGNMENTS
# =====================================================

def get_all_assignments():

    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM assignments
        ORDER BY first_seen DESC
        """
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_assignments_by_course(course_name):

    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM assignments
        WHERE course_name = ?
        ORDER BY first_seen DESC
        """,
        (course_name,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_assignment(assignment_id):

    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM assignments
        WHERE assignment_id = ?
        """,
        (assignment_id,)
    ).fetchone()

    conn.close()

    if row:
        return dict(row)

    return None


# =====================================================
# DASHBOARD
# =====================================================

def get_dashboard_stats():

    conn = get_connection()

    total = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        """
    ).fetchone()[0]

    pending = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE status='pending'
        """
    ).fetchone()[0]

    planned = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE status='planned'
        """
    ).fetchone()[0]

    in_progress = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE status='in_progress'
        """
    ).fetchone()[0]

    completed = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE status='completed'
        """
    ).fetchone()[0]

    uploaded = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignment_documents
        """
    ).fetchone()[0]

    solutions = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignment_solutions
        """
    ).fetchone()[0]

    conn.close()

    return {
        "total": total,
        "pending": pending,
        "planned": planned,
        "in_progress": in_progress,
        "completed": completed,
        "uploaded": uploaded,
        "solutions": solutions
    }


# =====================================================
# HIGH RISK
# =====================================================

def get_high_risk_assignments():

    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM assignments
        WHERE risk_score >= 0.7
        ORDER BY risk_score DESC
        """
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# =====================================================
# REPORTS
# =====================================================

def get_report(assignment_id):

    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM assignment_reports
        WHERE assignment_id = ?
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (assignment_id,)
    ).fetchone()

    conn.close()

    if not row:
        return None

    report = dict(row)

    try:
        report["report_json"] = json.loads(
            report["report_json"]
        )
    except:
        report["report_json"] = {}

    return report


# =====================================================
# PLANS
# =====================================================

def get_plan(assignment_id):

    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM assignment_plans
        WHERE assignment_id = ?
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (assignment_id,)
    ).fetchone()

    conn.close()

    if not row:
        return None

    plan = dict(row)

    try:
        plan["plan_json"] = json.loads(
            plan["plan_json"]
        )
    except:
        plan["plan_json"] = {}

    return plan


# =====================================================
# STATUS
# =====================================================

def update_status(
    assignment_id,
    status
):

    conn = get_connection()

    conn.execute(
        """
        UPDATE assignments
        SET status = ?
        WHERE assignment_id = ?
        """,
        (
            status,
            assignment_id
        )
    )

    conn.commit()
    conn.close()



# =====================================================
# COURSE STATS
# =====================================================

def get_course_stats(course_name):

    conn = get_connection()

    total = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE course_name = ?
        """,
        (course_name,)
    ).fetchone()[0]

    pending = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE course_name = ?
        AND status='pending'
        """,
        (course_name,)
    ).fetchone()[0]

    planned = conn.execute(
        """
        SELECT COUNT(*)
        FROM assignments
        WHERE course_name = ?
        AND status='planned'
        """,
        (course_name,)
    ).fetchone()[0]

    conn.close()

    return {
        "total": total,
        "pending": pending,
        "planned": planned
    }

#=============helper=====================
def has_document(
    assignment_id
):

    return (
        get_document_path(
            assignment_id
        )
        is not None
    )


def has_solution(
    assignment_id
):

    return (
        get_solution_path(
            assignment_id
        )
        is not None
    )


# =====================================================
# TEST
# =====================================================

if __name__ == "__main__":

    print("\nCourses:\n")
    print(get_courses())

    print("\nDashboard:\n")
    print(get_dashboard_stats())

    print("\nHigh Risk:\n")
    print(get_high_risk_assignments())


