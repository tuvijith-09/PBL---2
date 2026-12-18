
import pandas as pd


# --------------------------------------------------
# COMMON FILTER
# --------------------------------------------------

def prepare_timetable(timetable):

    df = timetable.copy()

    # Exclude Specialisation classes for current project scope
    df = df[
        ~df["subject"].astype(str).str.strip().isin(["MLC", "MLR"])
    ]

    return df


# --------------------------------------------------
# 1. CLASSROOM CONFLICT VALIDATION
# --------------------------------------------------

def check_classroom_conflicts(timetable):

    df = prepare_timetable(timetable)

    # Remove duplicate representations of the same class
    df = df.drop_duplicates(
        subset=[
            "year",
            "division",
            "batch",
            "subject",
            "day",
            "time_slot",
            "classroom",
            "entry_type"
        ]
    )

    # FCC paired rooms are physically connected.
    # C03 + C04 and C09 + C10 are treated as one space.
    # Identify FCC and Flexi combined teaching spaces
    entry_type = df["entry_type"].astype(str).str.lower()

    df["_conflict_room"] = (
        df["classroom"].astype(str).str.strip()
)

# FCC: C03 + C04
    df.loc[entry_type == "fcc", "_conflict_room"] = "FCC_COMBINED"

# Flexi: C09 + C10
    df.loc[entry_type == "flexi", "_conflict_room"] = "FLEXI_COMBINED"

    conflicts = []

    grouped = df.groupby(
        ["day", "time_slot", "_conflict_room"]
    )

    for (day, time_slot, classroom), group in grouped:

        unique_classes = group.drop_duplicates(
            subset=[
                "year",
                "division",
                "batch",
                "subject",
                "entry_type"
            ]
        )

        if len(unique_classes) > 1:

            conflicts.append({
                "day": day,
                "time_slot": time_slot,
                "classroom": classroom,
                "subjects": unique_classes["subject"].tolist(),
                "divisions": (
                    unique_classes["year"].astype(str) +
                    unique_classes["division"].astype(str)
                ).tolist()
            })

    return conflicts


# --------------------------------------------------
# 2. FACULTY CONFLICT VALIDATION
# --------------------------------------------------

def check_faculty_conflicts(timetable):

    df = prepare_timetable(timetable)

    # Remove rows without faculty information
    df = df[
        df["faculty"].notna() &
        (df["faculty"].astype(str).str.strip() != "")
    ]

    # DBMSL Year 2 C2 has two alternate-week teachers.
    # They are not simultaneous faculty assignments.
    df = df[
        ~(
            (df["subject"].astype(str).str.strip() == "DBMSL") &
            (df["year"].astype(str) == "2") &
            (df["division"].astype(str).str.upper() == "C") &
            (df["batch"].astype(str).str.upper() == "C2")
        )
    ]

    # Split faculty names if multiple names are stored in one cell
    df["faculty"] = df["faculty"].astype(str).str.split(",")

    df = df.explode("faculty")

    df["faculty"] = df["faculty"].astype(str).str.strip()

    # Normalize faculty aliases
    # GKD and GKDP refer to the same faculty member.
    df["faculty"] = df["faculty"].replace({
        "GKDP": "GKD"
    })

    # FCC paired rooms are one combined teaching space.
    # Flexi rooms remain independent.
    df["_conflict_room"] = (
        df["classroom"].astype(str).str.strip()
    )

    # FCC and Flexi are physically joined teaching spaces.
    combined_mask = (
    df["entry_type"].astype(str).str.lower().isin(
        ["fcc", "flexi"]
    )
)

    df.loc[combined_mask, "_conflict_room"] = "COMBINED_SPACE"
    conflicts = []

    # Group timetable entries by faculty, day and time
    grouped = df.groupby(
        ["faculty", "day", "time_slot"]
    )

    for (faculty, day, time_slot), group in grouped:

        # Remove duplicate representations of the same class.
        # FCC entries in paired rooms count as one class.
        # Flexi entries in different rooms remain separate.
        unique_classes = group.drop_duplicates(
            subset=[
                "year",
                "division",
                "batch",
                "subject",
                "_conflict_room"
            ]
        )

        if len(unique_classes) > 1:

            conflicts.append({
                "faculty": faculty,
                "day": day,
                "time_slot": time_slot,
                "classes": unique_classes["subject"].tolist(),
                "divisions": (
                    unique_classes["year"].astype(str) +
                    unique_classes["division"].astype(str)
                ).tolist(),
                "classrooms": unique_classes["classroom"].tolist()
            })

    return conflicts

# --------------------------------------------------
# 3. STUDENT CONFLICT VALIDATION
# --------------------------------------------------

def check_student_conflicts(student_assignments):

    df = student_assignments.copy()

    # Remove duplicate representations of the same class
    df = df.drop_duplicates(
        subset=[
            "student_id",
            "day",
            "time_slot",
            "subject",
            "classroom",
            "entry_type"
        ]
    )

    conflicts = []

    # Each student should attend only one class at a time
    grouped = df.groupby(
        ["student_id", "day", "time_slot"]
    )

    for (student_id, day, time_slot), group in grouped:

        if len(group) > 1:

            conflicts.append({
                "student_id": student_id,
                "day": day,
                "time_slot": time_slot,
                "subjects": group["subject"].tolist(),
                "classrooms": group["classroom"].tolist()
            })

    return conflicts

# --------------------------------------------------
# 4. PRACTICAL SESSION VALIDATION
# --------------------------------------------------


# --------------------------------------------------
# 4. PRACTICAL SESSION VALIDATION
# --------------------------------------------------

def check_practical_sessions(timetable):

    df = prepare_timetable(timetable)

    df = df[
        df["entry_type"].astype(str).str.lower() == "practical"
    ].copy()

    # Order of college timetable periods
    time_slots = [
        "9:00 - 9:55",
        "9:55 - 10:50",
        "10:50 - 11:45",
        "11:45 - 12:40",
        "12:40 - 1:35",
        "1:35 - 2:30",
        "2:30 - 3:25",
        "3:25 - 4:20"
    ]

    slot_order = {
        slot: index for index, slot in enumerate(time_slots)
    }

    # Normalize time formatting before matching
    df["time_slot"] = (
        df["time_slot"]
        .astype(str)
        .str.strip()
        .str.replace(r"\s*-\s*", " - ", regex=True)
    )

    df["slot_number"] = df["time_slot"].map(slot_order)

    conflicts = []

    # Identify individual practical sessions
    grouping_columns = [
        "year",
        "division",
        "batch",
        "subject",
        "day",
        "classroom"
    ]

    for keys, group in df.groupby(grouping_columns):

        group = group.drop_duplicates(
            subset=["time_slot"]
        ).copy()

        group = group.sort_values("slot_number")

        slots = group["slot_number"].tolist()

        # Split practicals into consecutive groups
        sessions = []
        current_session = []

        for slot in slots:

            if pd.isna(slot):
                continue

            if current_session and slot != current_session[-1] + 1:
                sessions.append(current_session)
                current_session = []

            current_session.append(slot)

        if current_session:
            sessions.append(current_session)

        # Every practical session must contain two periods
        for session in sessions:

            if len(session) != 2:

                conflicts.append({
                    "year": keys[0],
                    "division": keys[1],
                    "batch": keys[2],
                    "subject": keys[3],
                    "day": keys[4],
                    "classroom": keys[5],
                    "periods": len(session)
                })

    return conflicts
