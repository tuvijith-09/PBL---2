
import sys
from pathlib import Path
from datetime import datetime, timedelta

import pandas as pd

from distance_config import (
    DISTANCE_MODE,
    CLASSROOM_TO_CANTEEN_DISTANCE
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def simulate_arrivals(day):

    input_file = OUTPUT_DIR / f"visitors_{day}.csv"

    if not input_file.exists():
        raise FileNotFoundError(
            f"Visitor file not found: {input_file}"
        )

    visitors = pd.read_csv(input_file)

    if visitors.empty:
        print("No visitors available for simulation.")
        return

    results = []

    for _, student in visitors.iterrows():

        walking_speed = float(student["walking_speed"])
        transition_delay = float(student["transition_delay"])

        if walking_speed <= 0:
            raise ValueError(
                f"Invalid walking speed for {student['student_id']}"
            )

        # Calculate walking time
        walking_time = (
            CLASSROOM_TO_CANTEEN_DISTANCE / walking_speed
        )

        # Calculate total travel time
        total_travel_time = (
            transition_delay + walking_time
        )

        # Calculate arrival time
        lunch_start = datetime.strptime(
            student["lunch_start"], "%H:%M"
        )

        arrival_datetime = lunch_start + timedelta(
            seconds=total_travel_time
        )

        lunch_end = datetime.strptime(
            student["lunch_end"], "%H:%M"
        )

        # Check whether arrival is within lunch period
        if arrival_datetime <= lunch_end:
            arrival_status = "within_lunch_window"
        else:
            arrival_status = "outside_lunch_window"

        visitor = student.to_dict()

        visitor["distance_metres"] = (
            CLASSROOM_TO_CANTEEN_DISTANCE
        )

        visitor["walking_time_seconds"] = round(
            walking_time, 2
        )

        visitor["total_travel_time_seconds"] = round(
            total_travel_time, 2
        )

        visitor["arrival_time"] = (
            arrival_datetime.strftime("%H:%M:%S")
        )

        visitor["arrival_status"] = arrival_status

        results.append(visitor)

    arrival_df = pd.DataFrame(results)

    output_file = OUTPUT_DIR / f"arrivals_{day}.csv"

    arrival_df.to_csv(output_file, index=False)

    print("\n========== ARRIVAL SIMULATION ==========")
    print("Day:", day)
    print("Distance mode:", DISTANCE_MODE)
    print("Assumed distance:", CLASSROOM_TO_CANTEEN_DISTANCE, "metres")
    print("Total visitors:", len(arrival_df))

    print(
        "\nAverage walking time:",
        round(arrival_df["walking_time_seconds"].mean(), 2),
        "seconds"
    )

    print(
        "Average total travel time:",
        round(arrival_df["total_travel_time_seconds"].mean(), 2),
        "seconds"
    )

    print("\nArrival status:")
    print(arrival_df["arrival_status"].value_counts())

    print("\nVisitors by arrival time:")
    print(
        arrival_df.sort_values("arrival_time")[
            ["student_id", "lunch_start", "arrival_time",
             "total_travel_time_seconds", "arrival_status"]
        ].to_string(index=False)
    )

    print("\nSaved arrival data to:", output_file)


if __name__ == "__main__":

    valid_days = [
        "MON", "TUE", "WED",
        "THU", "FRI", "SAT"
    ]

    if len(sys.argv) != 2:
        print(
            "Usage: python "
            "canteen_management/arrival_simulation.py MON"
        )
        sys.exit(1)

    selected_day = sys.argv[1].upper()

    if selected_day not in valid_days:
        print("Invalid day.")
        sys.exit(1)

    simulate_arrivals(selected_day)
