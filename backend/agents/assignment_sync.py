import sqlite3
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime

from services.classroom_service import get_courses
from services.calender_service import get_events


def parse_event(event, course_name):

    description = event.get(
        "description",
        ""
    )

    classroom_link = ""

    match = re.search(
        r"https://classroom\.google\.com\S+",
        description
    )

    if match:
        classroom_link = match.group()

    deadline = ""

    if "start" in event:

        deadline = event["start"].get(
            "dateTime",
            event["start"].get(
                "date",
                ""
            )
        )

    return {

        "assignment_id":
            event["id"],

        "course_name":
            course_name,

        "title":
            event.get(
                "summary",
                ""
            ),

        "description":
            description,

        "deadline":
            deadline,

        "classroom_link":
            classroom_link,

        "status":
            "pending",

        "priority":
            None,

        "risk_score":
            None,

        "src":
            "google_calendar"
    }


def save_assignment(assignment):

    conn = sqlite3.connect(
        "database/assignments.db"
    )

    cursor = conn.cursor()

    now = datetime.now().isoformat()

    cursor.execute(
        """
        INSERT OR REPLACE INTO assignments
        (
            assignment_id,
            course_name,
            title,
            description,
            deadline,
            classroom_link,
            status,
            priority,
            risk_score,
            src,
            first_seen,
            last_updated
        )
        VALUES
        (
            ?,?,?,?,?,?,
            ?,?,?,?,
            ?,?
        )
        """,
        (
            assignment["assignment_id"],
            assignment["course_name"],
            assignment["title"],
            assignment["description"],
            assignment["deadline"],
            assignment["classroom_link"],
            assignment["status"],
            assignment["priority"],
            assignment["risk_score"],
            assignment["src"],
            now,
            now
        )
    )

    conn.commit()
    conn.close()


def sync_assignments():

    total = 0

    courses = get_courses()

    for course in courses:

        calendar_id = course.get(
            "calendarId"
        )

        if not calendar_id:
            continue

        events = get_events(
            calendar_id
        )

        for event in events:

            title = event.get(
                "summary",
                ""
            )

            if (
                "assignment"
                not in title.lower()
            ):
                continue

            assignment = parse_event(
                event,
                course["name"]
            )

            save_assignment(
                assignment
            )

            total += 1

            print(
                f"Saved: {assignment['title']}"
            )

    print(
        f"\nTotal Assignments Saved: {total}"
    )

def load_pending_assignments():

    conn = sqlite3.connect("database/assignments.db")
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    rows = cursor.execute(
        """
        SELECT *
        FROM assignments
        WHERE status = 'pending'
        """
    ).fetchall()

    assignments = [
        dict(row)
        for row in rows
    ]

    conn.close()

    return assignments
