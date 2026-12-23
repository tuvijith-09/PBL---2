
import pandas as pd

from scenario_engine.validate_scenario import check_practical_sessions


# Load original college timetable
timetable = pd.read_csv(
    "timetable/all_divisions_structured.csv"
)

# Validate practical sessions
conflicts = check_practical_sessions(timetable)

print("\n--- PRACTICAL SESSION VALIDATION ---")

if conflicts:
    print("Total practical session issues:", len(conflicts))

    for conflict in conflicts:
        print("\nYear:", conflict["year"])
        print("Division:", conflict["division"])
        print("Batch:", conflict["batch"])
        print("Subject:", conflict["subject"])
        print("Day:", conflict["day"])
        print("Classroom:", conflict["classroom"])
        print("Number of periods:", conflict["periods"])

else:
    print("All practical sessions have exactly two consecutive periods!")
