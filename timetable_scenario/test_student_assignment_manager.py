
import pandas as pd

from scenario_engine.student_assignment_manager import (
    generate_student_assignments,
    save_student_assignments
)


# Load original student population
students = pd.read_csv(
    "virtual_students/virtual_students.csv"
)

# Load original timetable
timetable = pd.read_csv(
    "timetable/all_divisions_structured.csv"
)

# Generate student assignments
assignments = generate_student_assignments(
    students,
    timetable
)

# Save test output separately.
# Do not overwrite the original assignments.
save_student_assignments(
    assignments,
    "scenario_engine/scenarios/test_student_assignments.csv"
)

print("\n--- ASSIGNMENT SUMMARY ---")

print("\nAssignments by class type:")
print(assignments["entry_type"].value_counts())

print("\nUnique students assigned:")
print(assignments["student_id"].nunique())

print("\nUnique student IDs in population:")
print(students["student_id"].nunique())

print("\nFCC/Flexi room distribution:")

shared = assignments[
    assignments["entry_type"].isin(["fcc", "flexi"])
]

if not shared.empty:

    print(
        shared.groupby(
            [
                "year",
                "division",
                "day",
                "time_slot",
                "subject",
                "classroom"
            ]
        ).size().to_string()
    )
