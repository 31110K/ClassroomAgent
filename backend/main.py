# backend/main.py

from apscheduler.schedulers.blocking import (
    BlockingScheduler
)

from agents.graph import academic_graph

from agents.assignment_sync import (
    sync_assignments
)

from agents.assignment_sync import (
    load_pending_assignments
)

import traceback


def run_cycle():

    print("\n================================")
    print("SYNC CYCLE STARTED")
    print("================================")

    try:

        # Fetch new assignments
        sync_assignments()

        assignments = (
            load_pending_assignments()
        )

        print(
            f"\nPending Assignments: "
            f"{len(assignments)}"
        )

        for assignment in assignments:

            try:

                print(
                    f"\nProcessing: "
                    f"{assignment['title']}"
                )

                result = academic_graph.invoke(
                    {
                        "assignment": assignment,
                        "is_document_uploaded":
                            bool(
                                assignment.get(
                                    "document_uploaded",
                                    0
                                )
                            )
                    }
                )

                print(
                    f"Completed: "
                    f"{assignment['title']}"
                )

            except Exception:

                traceback.print_exc()

        print("\nCycle Complete")

    except Exception:

        traceback.print_exc()


scheduler = BlockingScheduler()

scheduler.add_job(
    run_cycle,
    trigger="cron",
    hour=7,
    minute=0
)

# Run once immediately
run_cycle()

print("\nScheduler Started")

scheduler.start()