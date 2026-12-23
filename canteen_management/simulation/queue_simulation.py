
import sys
import random
import heapq
from pathlib import Path
from datetime import datetime
from collections import defaultdict

import pandas as pd

from queue_config import COUNTERS, RANDOM_SEED


OUTPUT_DIR = Path(__file__).resolve().parent / "output"

COUNTER_ORDER = [
    "food",
    "juice",
    "hot_beverage"
]


def to_seconds(time_string):
    time_value = datetime.strptime(
        time_string, "%H:%M:%S"
    )

    return (
        time_value.hour * 3600
        + time_value.minute * 60
        + time_value.second
    )


def format_time(seconds):
    seconds = int(seconds)

    return (
        f"{seconds // 3600:02d}:"
        f"{(seconds % 3600) // 60:02d}:"
        f"{seconds % 60:02d}"
    )


def simulate_queues(day):

    input_file = OUTPUT_DIR / f"arrivals_{day}.csv"

    if not input_file.exists():
        raise FileNotFoundError(input_file)

    arrivals = pd.read_csv(input_file)

    if arrivals.empty:
        print("No visitors available.")
        return

    rng = random.Random(RANDOM_SEED)

    students = {}
    events = []
    event_id = 0

    # --------------------------------
    # 1. Select counters for students
    # --------------------------------

    for _, student in arrivals.iterrows():

        student_id = student["student_id"]

        selected_counters = []

        for counter in COUNTER_ORDER:

            probability = COUNTERS[counter][
                "selection_probability"
            ]

            if rng.random() < probability:
                selected_counters.append(counter)

        students[student_id] = {
            "route": selected_counters,
            "next_counter": 0
        }

        # Students who select no counter
        # do not enter any service queue.
        if not selected_counters:
            continue

        arrival_time = to_seconds(
            student["arrival_time"]
        )

        heapq.heappush(
            events,
            (
                arrival_time,
                event_id,
                "arrival",
                student_id,
                selected_counters[0]
            )
        )

        event_id += 1

    # --------------------------------
    # 2. Initialize separate queues
    # --------------------------------

    waiting_queues = {
        counter: []
        for counter in COUNTER_ORDER
    }

    server_busy = {
        counter: False
        for counter in COUNTER_ORDER
    }

    maximum_queue = defaultdict(int)

    queue_results = []

    # --------------------------------
    # 3. Process queue events
    # --------------------------------

    while events:

        current_time = events[0][0]

        # Process every event at the same time
        # before starting new services.
        while events and events[0][0] == current_time:

            current_events = []

            while events and events[0][0] == current_time:
                current_events.append(
                    heapq.heappop(events)
                )

            # Process completions before new arrivals.
            current_events.sort(
                key=lambda event: (
                    0 if event[2] == "completion" else 1,
                    event[1]
                )
            )

            for _, _, event_type, student_id, counter in current_events:

                if event_type == "completion":

                    server_busy[counter] = False

                    student_data = students[student_id]

                    student_data["next_counter"] += 1

                    # Send student to the next selected counter.
                    if student_data["next_counter"] < len(
                        student_data["route"]
                    ):

                        next_counter = student_data["route"][
                            student_data["next_counter"]
                        ]

                        heapq.heappush(
                            events,
                            (
                                current_time,
                                event_id,
                                "arrival",
                                student_id,
                                next_counter
                            )
                        )

                        event_id += 1

                elif event_type == "arrival":

                    waiting_queues[counter].append(
                        (student_id, current_time)
                    )

        # --------------------------------
        # 4. Start service at free counters
        # --------------------------------

        for counter in COUNTER_ORDER:

            queue = waiting_queues[counter]

            if not server_busy[counter] and queue:

                next_student, queue_join_time = queue.pop(0)

                service_start = current_time

                service_time = COUNTERS[counter][
                    "service_time_seconds"
                ]

                service_end = (
                    service_start + service_time
                )

                selected_route = ", ".join(
                    students[next_student]["route"]
                )

                queue_results.append({

                    "student_id": next_student,

                    "selected_counters": selected_route,

                    "counter": counter,

                    "queue_join_time": format_time(
                        queue_join_time
                    ),

                    "service_start_time": format_time(
                        service_start
                    ),

                    "waiting_time_seconds": (
                        service_start - queue_join_time
                    ),

                    "service_time_seconds": service_time,

                    "service_end_time": format_time(
                        service_end
                    )
                })

                server_busy[counter] = True

                heapq.heappush(
                    events,
                    (
                        service_end,
                        event_id,
                        "completion",
                        next_student,
                        counter
                    )
                )

                event_id += 1

            # Count only students actually waiting,
            # excluding the student currently being served.
            maximum_queue[counter] = max(
                maximum_queue[counter],
                len(queue)
            )

    # --------------------------------
    # 5. Save queue results
    # --------------------------------

    columns = [
        "student_id",
        "selected_counters",
        "counter",
        "queue_join_time",
        "service_start_time",
        "waiting_time_seconds",
        "service_time_seconds",
        "service_end_time"
    ]

    result_df = pd.DataFrame(
        queue_results,
        columns=columns
    )

    output_file = OUTPUT_DIR / f"queue_{day}.csv"

    result_df.to_csv(
        output_file,
        index=False
    )

    # --------------------------------
    # 6. Display summary
    # --------------------------------

    total_visitors = len(arrivals)

    students_with_purchases = sum(
        1 for student in students.values()
        if student["route"]
    )

    print("\n========== QUEUE SIMULATION ==========")

    print("Day:", day)

    print("Total visitors:", total_visitors)

    print(
        "Students selecting at least one counter:",
        students_with_purchases
    )

    print(
        "Students selecting no counter:",
        total_visitors - students_with_purchases
    )

    print("Total counter visits:", len(result_df))

    print("\nCounter-wise results:")

    for counter in COUNTER_ORDER:

        counter_data = result_df[
            result_df["counter"] == counter
        ]

        print(f"\n{counter.upper()}")

        print("Total visits:", len(counter_data))

        if not counter_data.empty:

            print(
                "Average waiting time:",
                round(
                    counter_data[
                        "waiting_time_seconds"
                    ].mean(),
                    2
                ),
                "seconds"
            )

            print(
                "Maximum waiting queue:",
                maximum_queue[counter]
            )

        else:
            print("No visits recorded.")

    print("\nSaved queue data to:", output_file)


if __name__ == "__main__":

    valid_days = [
        "MON", "TUE", "WED",
        "THU", "FRI", "SAT"
    ]

    if len(sys.argv) != 2:

        print(
            "Usage: python "
            "canteen_management/queue_simulation.py MON"
        )

        sys.exit(1)

    selected_day = sys.argv[1].upper()

    if selected_day not in valid_days:

        print("Invalid day.")

        sys.exit(1)

    simulate_queues(selected_day)
