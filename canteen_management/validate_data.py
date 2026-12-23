
from pathlib import Path
import pandas as pd

# Locate the main project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Load existing datasets
students = pd.read_csv(
    PROJECT_DIR / "virtual_students" / "virtual_students.csv"
)

assignments = pd.read_csv(
    PROJECT_DIR / "timetable" / "student_class_assignments.csv"
)

timetable = pd.read_csv(
    PROJECT_DIR / "timetable" / "all_divisions_structured.csv"
)

print("\n========== STUDENT POPULATION ==========")

print("Total students:", len(students))
print("Unique student IDs:", students["student_id"].nunique())

print("\nStudents per year and division:")
print(
    students.groupby(["year", "division"]).size()
)

print("\nStudents per batch:")
print(
    students.groupby(["year", "division", "batch"]).size()
)

print("\nCanteen preference distribution:")
print(students["canteen_preference"].value_counts())

print("\nWalking speed statistics:")
print(students["walking_speed"].describe())


print("\n========== STUDENT TIMETABLE ASSIGNMENTS ==========")

print("Total assignment records:", len(assignments))

print(
    "Unique students with assignments:",
    assignments["student_id"].nunique()
)

print("\nAssignments per student:")
print(assignments.groupby("student_id").size().describe())

# Check whether student IDs match
student_ids = set(students["student_id"])
assignment_ids = set(assignments["student_id"])

print("\nStudents without timetable assignments:")
print(len(student_ids - assignment_ids))

print("\nAssignment records belonging to unknown students:")
print(len(assignment_ids - student_ids))


print("\n========== INTEGRATED TIMETABLE ==========")

print("Total timetable entries:", len(timetable))

print("\nYears and divisions:")
print(timetable.groupby(["year", "division"]).size())

print("\nDays available:")
print(sorted(timetable["day"].dropna().unique()))

print("\nTime slots available:")
print(sorted(timetable["time_slot"].dropna().unique()))

print("\nEntry types:")
print(timetable["entry_type"].value_counts())

print("\nTarget groups:")
print(timetable["target_group"].value_counts())


print("\n========== MISSING DATA CHECK ==========")

print("\nMissing values in student dataset:")
print(students.isnull().sum())

print("\nMissing values in assignment dataset:")
print(assignments.isnull().sum())

print("\nMissing values in integrated timetable:")
print(timetable.isnull().sum())

print("\n========== VALIDATION COMPLETED ==========")
