
import pandas as pd

# ==========================================
# STEP 1: LOAD STUDENT AND TIMETABLE DATA
# ==========================================

students = pd.read_csv("virtual_students/virtual_students.csv")
timetable = pd.read_csv("timetable/all_divisions_structured.csv")

assignment_data = []


# ==========================================
# STEP 2: HANDLE THEORY AND PRACTICAL CLASSES
# ==========================================

regular_classes = timetable[
    ~timetable["entry_type"].isin(["fcc", "flexi"])
].copy()

# Combine entries belonging to the same class.
# This handles classes where multiple faculty members
# are listed for the same batch, room and time slot.

group_columns = [
    "year", "division", "day", "time_slot",
    "subject", "batch", "classroom", "entry_type"
]

regular_classes = regular_classes.groupby(
    group_columns,
    sort=False,
    dropna=False
).agg(
    faculty=("faculty", lambda x: ", ".join(
        x.dropna().astype(str).unique()
    ))
).reset_index()


for _, class_entry in regular_classes.iterrows():

    selected = students[
        (students["year"] == class_entry["year"]) &
        (students["division"] == class_entry["division"])
    ]

    # Practical classes: only the specified batch attends.
    if class_entry["entry_type"] == "practical":

        selected = selected[
            selected["batch"] == class_entry["batch"]
        ]

    # Theory classes: all students of the division attend.
    elif class_entry["entry_type"] != "theory":

        continue

    for _, student in selected.iterrows():

        assignment_data.append({
            "student_id": student["student_id"],
            "year": class_entry["year"],
            "division": class_entry["division"],
            "batch": student["batch"],
            "subject": class_entry["subject"],
            "day": class_entry["day"],
            "time_slot": class_entry["time_slot"],
            "faculty": class_entry["faculty"],
            "classroom": class_entry["classroom"],
            "entry_type": class_entry["entry_type"]
        })


# ==========================================
# STEP 3: HANDLE FCC AND FLEXI CLASSES
# ==========================================

shared_classes = timetable[
    timetable["entry_type"].isin(["fcc", "flexi"])
].copy()

group_columns = [
    "year", "division", "day", "time_slot",
    "subject", "entry_type"
]

for _, session in shared_classes.groupby(
    group_columns,
    sort=False,
    dropna=False
):

    year = session.iloc[0]["year"]
    division = session.iloc[0]["division"]

    # Get all alternative classrooms for this session.
    rooms = session["classroom"].dropna().drop_duplicates().tolist()

    if not rooms:
        print(
            "WARNING: No classroom found for",
            session.iloc[0]["subject"],
            year,
            division
        )
        continue

    # Select all students belonging to this division.
    selected = students[
        (students["year"] == year) &
        (students["division"] == division)
    ]

    # Shuffle students, keeping the allocation reproducible.
    selected = selected.sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    # Divide students as evenly as possible among rooms.
    total = len(selected)
    base = total // len(rooms)
    remainder = total % len(rooms)

    start = 0

    for room_index, room in enumerate(rooms):

        room_size = base + (
            1 if room_index < remainder else 0
        )

        room_students = selected.iloc[
            start:start + room_size
        ]

        start += room_size

        for _, student in room_students.iterrows():

            assignment_data.append({
                "student_id": student["student_id"],
                "year": year,
                "division": division,
                "batch": student["batch"],
                "subject": session.iloc[0]["subject"],
                "day": session.iloc[0]["day"],
                "time_slot": session.iloc[0]["time_slot"],
                "faculty": ", ".join(
                    session["faculty"].dropna().astype(str).unique()
                ),
                "classroom": room,
                "entry_type": session.iloc[0]["entry_type"]
            })


# ==========================================
# STEP 4: SAVE STUDENT-CLASS ASSIGNMENTS
# ==========================================

assignment_df = pd.DataFrame(assignment_data)

output_path = "timetable/student_class_assignments.csv"

assignment_df.to_csv(
    output_path,
    index=False
)


# ==========================================
# STEP 5: DISPLAY SUMMARY
# ==========================================

print("\nSTUDENT ASSIGNMENTS CREATED SUCCESSFULLY!")

print("\nTotal assignments:", len(assignment_df))

print("\nAssignments by class type:")
print(assignment_df["entry_type"].value_counts())

print("\nFCC and Flexi classroom distribution:")

shared_assignments = assignment_df[
    assignment_df["entry_type"].isin(["fcc", "flexi"])
]

print(
    shared_assignments.groupby(
        [
            "year", "division", "day", "time_slot",
            "subject", "classroom"
        ]
    ).size().to_string()
)

# Check DBMSL faculty combination.
print("\nDBMSL faculty verification:")

dbmsl = assignment_df[
    assignment_df["subject"].astype(str).str.strip() == "DBMSL"
]

if not dbmsl.empty:
    print(
        dbmsl[
            ["year", "division", "day", "time_slot",
             "batch", "faculty", "classroom"]
        ].drop_duplicates().to_string(index=False)
    )

print("\nSaved file:", output_path)
