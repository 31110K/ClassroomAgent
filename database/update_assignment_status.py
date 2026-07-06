import sqlite3


def update_assignment_status(
    assignment_id,
    status
):

    conn = sqlite3.connect(
        "database/assignments.db"
    )

    cursor = conn.cursor()

    cursor.execute(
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