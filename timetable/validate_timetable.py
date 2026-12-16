
import pandas as pd

# Load student-class assignments
df = pd.read_csv("timetable/student_class_assignments.csv")

print("\nTIMETABLE VALIDATION STARTED")

# Find students assigned to multiple classes
# during the same day and time slot.

conflicts = df[
    df.duplicated(
        subset=["student_id", "day", "time_slot"],
        keep=False
    )
].copy()

if conflicts.empty:

    print("\nSUCCESS! No student timetable conflicts found.")

else:

    print("\nPOSSIBLE STUDENT CONFLICTS FOUND!")

    print("\nConflicting assignments:")

    print(
        conflicts[
            [
                "student_id",
                "subject",
                "day",
                "time_slot",
                "classroom",
                "faculty",
                "entry_type"
            ]
        ].sort_values(
            ["student_id", "day", "time_slot"]
        ).to_string(index=False)
    )

    print(
        "\nTotal conflicting records:",
        len(conflicts)
    )

    print(
        "Students affected:",
        conflicts["student_id"].nunique()
    )

print("\nVALIDATION COMPLETED!")
