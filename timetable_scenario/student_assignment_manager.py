
import os
import pandas as pd


# --------------------------------------------------
# GENERATE STUDENT ASSIGNMENTS FROM A TIMETABLE
# --------------------------------------------------

def generate_student_assignments(students, timetable):

    students = students.copy()
    timetable = timetable.copy()

    assignment_data = []

    # Normalize entry types for consistent comparisons
    timetable["entry_type"] = (
        timetable["entry_type"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    # Exclude Specialisation classes for current project scope
    timetable = timetable[
        ~timetable["subject"].astype(str).str.strip().isin(
            ["MLC", "MLR"]
        )
    ]

    # --------------------------------------------------
    # 1. THEORY AND PRACTICAL CLASSES
    # --------------------------------------------------

    regular_classes = timetable[
        ~timetable["entry_type"].isin(["fcc", "flexi"])
    ].copy()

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

        # Practical: only the specified batch attends
                # Practical: only the specified batch attends
        if class_entry["entry_type"] == "practical":

            selected = selected[
                selected["batch"] == class_entry["batch"]
            ]

        # Theory, self-study and activity:
        # all students of the division attend
        elif class_entry["entry_type"] in [
            "theory", "self_study", "activity"
        ]:

            pass

        else:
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

    # --------------------------------------------------
    # 2. FCC AND FLEXI CLASSES
    # --------------------------------------------------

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

        # Get all rooms belonging to this session
        rooms = (
            session["classroom"]
            .dropna()
            .astype(str)
            .str.strip()
            .drop_duplicates()
            .tolist()
        )

        if not rooms:
            print(
                "WARNING: No classroom found for",
                session.iloc[0]["subject"],
                year,
                division
            )
            continue

        selected = students[
            (students["year"] == year) &
            (students["division"] == division)
        ]

        # Reproducible student distribution
        selected = selected.sample(
            frac=1,
            random_state=42
        ).reset_index(drop=True)

        # Divide students evenly between rooms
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
                        session["faculty"]
                        .dropna()
                        .astype(str)
                        .unique()
                    ),
                    "classroom": room,
                    "entry_type": session.iloc[0]["entry_type"]
                })

    # --------------------------------------------------
    # 3. CREATE DATAFRAME
    # --------------------------------------------------

    columns = [
        "student_id",
        "year",
        "division",
        "batch",
        "subject",
        "day",
        "time_slot",
        "faculty",
        "classroom",
        "entry_type"
    ]

    assignment_df = pd.DataFrame(
        assignment_data,
        columns=columns
    )

    return assignment_df


# --------------------------------------------------
# SAVE SCENARIO-SPECIFIC STUDENT ASSIGNMENTS
# --------------------------------------------------

def save_student_assignments(
    assignment_df,
    output_path
):

    directory = os.path.dirname(output_path)

    if directory:
        os.makedirs(directory, exist_ok=True)

    assignment_df.to_csv(
        output_path,
        index=False
    )

    print("\nStudent assignments saved successfully!")
    print("Total assignments:", len(assignment_df))
    print("Saved file:", output_path)
