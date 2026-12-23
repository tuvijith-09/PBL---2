
import pandas as pd

from scenario_engine.validate_scenario import check_student_conflicts


# Load scenario student assignments
assignments = pd.read_csv(
    "scenario_engine/scenarios/integration_test_student_assignments.csv"
)

# Check student conflicts
conflicts = check_student_conflicts(assignments)

print("\n--- STUDENT CONFLICT VALIDATION ---")

if conflicts:
    print("Total student conflicts:", len(conflicts))

    for conflict in conflicts[:10]:
        print("\nStudent:", conflict["student_id"])
        print("Day:", conflict["day"])
        print("Time:", conflict["time_slot"])
        print("Subjects:", conflict["subjects"])
        print("Classrooms:", conflict["classrooms"])

else:
    print("No student conflicts found!")
