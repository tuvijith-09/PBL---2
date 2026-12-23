
import random
import sys
from pathlib import Path

import pandas as pd

from break_schedule import BREAK_SCHEDULE


# =====================================
# CONFIGURATION
# =====================================

RANDOM_SEED = 42

DAY_SEED_OFFSETS = {
    "MON": 1,
    "TUE": 2,
    "WED": 3,
    "THU": 4,
    "FRI": 5,
    "SAT": 6
}

# Provisional assumptions, not real survey data
VISIT_PROBABILITY = {
    "high": 0.80,
    "medium": 0.50,
    "low": 0.20
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent

STUDENT_FILE = (
    PROJECT_ROOT /
    "virtual_students" /
    "virtual_students.csv"
)

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


# =====================================
# IDENTIFY STUDENT SECTION
# =====================================

def get_section(student):

    year = int(student["year"])

    if year == 2:
        year_name = "SY"
    elif year == 3:
        year_name = "TY"
    else:
        raise ValueError(
            f"Unknown student year: {year}"
        )

    return f"{year_name}_{student['division']}"


# =====================================
# GENERATE VISITORS
# =====================================

def generate_visitors(day):

    rng = random.Random(
        RANDOM_SEED + DAY_SEED_OFFSETS[day]
    )

    students = pd.read_csv(STUDENT_FILE)

    visitors = []
    eligible_students = 0
    students_without_lunch = 0

    for _, student in students.iterrows():

        section = get_section(student)

        # Get the section's lunch timing
        lunch = BREAK_SCHEDULE[section].get(day)

        # Students may have classes but no scheduled lunch.
        # They remain in the population but are not
        # eligible for this scheduled-lunch simulation.
        if lunch is None:
            students_without_lunch += 1
            continue

        eligible_students += 1

        preference = str(
            student["canteen_preference"]
        ).strip().lower()

        probability = VISIT_PROBABILITY.get(preference)

        if probability is None:
            raise ValueError(
                f"Unknown preference: {preference}"
            )

        if rng.random() < probability:

            visitor = student.to_dict()

            visitor["section"] = section
            visitor["day"] = day
            visitor["lunch_start"] = lunch[0]
            visitor["lunch_end"] = lunch[1]

            visitors.append(visitor)

    return (
        pd.DataFrame(visitors),
        len(students),
        eligible_students,
        students_without_lunch
    )


# =====================================
# MAIN PROGRAM
# =====================================

if __name__ == "__main__":

    valid_days = [
        "MON", "TUE", "WED",
        "THU", "FRI", "SAT"
    ]

    if len(sys.argv) != 2:

        print(
            "Usage: python "
            "canteen_management/visitor_simulation.py MON"
        )

        sys.exit(1)

    selected_day = sys.argv[1].upper()

    if selected_day not in valid_days:

        print(
            "Invalid day. Use MON, TUE, WED, "
            "THU, FRI or SAT."
        )

        sys.exit(1)

    (
        visitor_df,
        total_students,
        eligible_students,
        students_without_lunch
    ) = generate_visitors(selected_day)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        OUTPUT_DIR /
        f"visitors_{selected_day}.csv"
    )

    visitor_df.to_csv(
        output_file,
        index=False
    )

    print("\n========== VISITOR SIMULATION ==========")

    print("Day:", selected_day)
    print("Total student population:", total_students)
    print("Students with scheduled lunch:", eligible_students)
    print("Students without scheduled lunch:", students_without_lunch)
    print("Total visitors:", len(visitor_df))

    print(
        "Eligible students not visiting:",
        eligible_students - len(visitor_df)
    )

    if not visitor_df.empty:

        print("\nVisitors by section:")

        print(
            visitor_df["section"].value_counts()
        )

    else:

        print("\nNo visitors generated for this day.")

    print("\nSaved visitor list to:", output_file)
