
from scenario_engine.scenario_manager import ScenarioManager
from scenario_engine.validate_scenario import check_classroom_conflicts

# Load the actual college timetable
manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# Check classroom conflicts across all four divisions
conflicts = check_classroom_conflicts(
    manager.current_scenario
)

print("\n--- ACTUAL TIMETABLE: CLASSROOM VALIDATION ---")

if conflicts:
    print("Total classroom conflicts:", len(conflicts))

    for conflict in conflicts:
        print("\nClassroom:", conflict["classroom"])
        print("Day:", conflict["day"])
        print("Time:", conflict["time_slot"])
        print("Classes:", conflict["classes"])
        print("Divisions:", conflict["divisions"])

else:
    print("No classroom conflicts found!")
