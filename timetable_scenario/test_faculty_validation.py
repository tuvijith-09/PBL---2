import pandas as pd

from scenario_engine.validate_scenario import check_faculty_conflicts

# Load original timetable
df = pd.read_csv("timetable/all_divisions_structured.csv")

# Run faculty validation
conflicts = check_faculty_conflicts(df)

print("\n--- FACULTY CONFLICT VALIDATION ---")

if not conflicts:
    print("No faculty conflicts found!")

else:
    print("Total faculty conflicts:", len(conflicts))

    for conflict in conflicts:
        print("\nFaculty:", conflict["faculty"])
        print("Day:", conflict["day"])
        print("Time:", conflict["time_slot"])
        print("Classes:", conflict["classes"])
        print("Divisions:", conflict["divisions"])
        print("Classrooms:", conflict["classrooms"])