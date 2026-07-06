from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]

sys.path.append(str(ROOT_DIR))

from database.save_report import (
    save_report
)

from database.save_plan import (
    save_plan
)

from database.update_assignment_status import (
    update_assignment_status
)


def execution_agent(state):

    assignment_id = (
        state["assignment"]
        ["assignment_id"]
    )

    try:

        if state.get("report"):

            save_report(
                assignment_id,
                state["report"]
            )

        if state.get("plan"):

            save_plan(
                assignment_id,
                state["plan"]
            )

        update_assignment_status(
            assignment_id,
            "planned"
        )

        return {
            "saved": True
        }

    except Exception as e:

        print(
            f"Execution Error: {e}"
        )

        return {
            "saved": False
        }