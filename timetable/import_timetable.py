
import pandas as pd

file_path = "timetable/college_timetable.xlsx"

sheet_details = {
    "SYCSB": {"year": 2, "division": "B"},
    "SYCSC": {"year": 2, "division": "C"},
    "TYCSB": {"year": 3, "division": "B"},
    "TYCSC": {"year": 3, "division": "C"}
}

timetable_data = []

for sheet, details in sheet_details.items():

    df = pd.read_excel(
        file_path,
        sheet_name=sheet,
        header=None
    )

    time_slots = df.iloc[3, 1:9].tolist()

    for row_index in range(4, 10):

        day = str(df.iloc[row_index, 0]).strip()

        for col_index in range(1, 9):

            time_slot = time_slots[col_index - 1]
            cell_value = df.iloc[row_index, col_index]

            if pd.isna(cell_value):
                continue

            entries = str(cell_value).split("\n")

            for entry in entries:

                entry = entry.strip()

                if not entry:
                    continue

                if (
                    entry.lower() == "lunch"
                    or entry.startswith("Open Elective")
                    or entry.startswith("Specialization")
                    or entry.startswith("Minor")
                    or entry.startswith("Only Minor")
                ):
                    continue

                parts = [part.strip() for part in entry.split(":")]

                record = {
                    "year": details["year"],
                    "division": details["division"],
                    "day": day,
                    "time_slot": time_slot,
                    "entry": entry,
                    "subject": None,
                    "batch": None,
                    "faculty": None,
                    "classroom": None,
                    "entry_type": "other",
                    "target_group": None
                }

                if entry.upper() == "ELH":

                    record["subject"] = "ELH"
                    record["entry_type"] = "elh"
                    record["target_group"] = "separate"

                elif entry.lower() == "mentor mentee":

                    record["subject"] = entry
                    record["entry_type"] = "mentor_mentee"

                elif len(parts) == 4 and all(parts):

                    record["subject"] = parts[0]
                    record["batch"] = parts[1]
                    record["faculty"] = parts[2]
                    record["classroom"] = parts[3]

                    if parts[0] == "FCC":

                        record["entry_type"] = "fcc"
                        record["target_group"] = "all_batches"

                    else:

                        record["entry_type"] = "practical"
                        record["target_group"] = parts[1]

                elif len(parts) == 3 and all(parts):

                    record["subject"] = parts[0]
                    record["faculty"] = parts[1]
                    record["classroom"] = parts[2]

                    if parts[0].lower() == "flexi":

                        record["entry_type"] = "flexi"
                        record["target_group"] = "all_batches"

                    else:

                        record["entry_type"] = "theory"
                        record["target_group"] = "all_batches"

                else:

                    record["subject"] = parts[0]
                    record["entry_type"] = "incomplete"

                timetable_data.append(record)


timetable_df = pd.DataFrame(timetable_data)

output_path = "timetable/all_divisions_structured.csv"

timetable_df.to_csv(output_path, index=False)

print("\nALL DIVISIONS PROCESSED SUCCESSFULLY!")

print("\nTotal entries:", len(timetable_df))

print("\nEntries by division:")
print(
    timetable_df.groupby(
        ["year", "division"]
    ).size()
)

print("\nEntry type distribution:")
print(timetable_df["entry_type"].value_counts())

print("\nINCOMPLETE TIMETABLE ENTRIES:")

incomplete_df = timetable_df[
    timetable_df["entry_type"] == "incomplete"
]

print(
    incomplete_df[
        ["year", "division", "day", "time_slot", "entry"]
    ].to_string(index=False)
)

print("\nSaved file:", output_path)
