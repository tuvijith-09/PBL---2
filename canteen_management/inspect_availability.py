
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TIMETABLE_FILE = (
    PROJECT_ROOT / "timetable" /
    "all_divisions_structured.csv"
)

ASSIGNMENT_FILE = (
    PROJECT_ROOT / "timetable" /
    "student_class_assignments.csv"
)

timetable = pd.read_csv(TIMETABLE_FILE)
assignments = pd.read_csv(ASSIGNMENT_FILE)

print("\n========== TIMETABLE ENTRY TYPES ==========")
print(timetable["entry_type"].value_counts(dropna=False))

print("\n========== ELH IN INTEGRATED TIMETABLE ==========")

elh = timetable[
    timetable["entry_type"].astype(str).str.contains(
        "elh", case=False, na=False
    )
]

columns = [
    "year", "division", "day", "time_slot",
    "entry", "subject", "batch",
    "entry_type", "target_group"
]

print(elh[columns].to_string(index=False))

print("\n========== ELH IN STUDENT ASSIGNMENTS ==========")

print(assignments["entry_type"].value_counts(dropna=False))

student_elh = assignments[
    assignments["entry_type"].astype(str).str.contains(
        "elh", case=False, na=False
    )
]

print(student_elh.head(20).to_string(index=False))

print("\n========== ASSIGNMENT SAMPLE ==========")
print(assignments.head(10).to_string(index=False))
