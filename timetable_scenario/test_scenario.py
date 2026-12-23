
from timetable_scenario.scenario_manager import ScenarioManager
import os

# Load the original timetable
manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# Display the original lab session
print("\n--- ORIGINAL LAB SESSION ---")

original_lab = manager.find_lab_session(
    year=2,
    division="B",
    day="MON",
    subject="DSL",
    batch="B1"
)

print(original_lab[
    ["subject", "batch", "time_slot", "classroom"]
])

# Move both periods of the lab
print("\n--- MOVING LAB SESSION ---")

manager.move_lab_session(
    year=2,
    division="B",
    day="MON",
    subject="DSL",
    batch="B1",
    new_first_time_slot="1:35- 2:30"
)

# Display the updated lab session
print("\n--- UPDATED LAB SESSION ---")

updated_lab = manager.find_lab_session(
    year=2,
    division="B",
    day="MON",
    subject="DSL",
    batch="B1"
)

print(updated_lab[
    ["subject", "batch", "time_slot", "classroom"]
])

# Test cancellation with self-study replacement

print("\n--- TESTING CLASS CANCELLATION ---")

manager.reset_scenario()

# Select the original DBMS theory class
manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="self_study"
)

# Display the replacement
result = manager.current_scenario[
    (manager.current_scenario["year"] == 2) &
    (manager.current_scenario["division"] == "B") &
    (manager.current_scenario["day"] == "MON") &
    (manager.current_scenario["time_slot"] == "9:00 - 9:55")
]

print(result[
    ["subject", "time_slot", "classroom", "entry_type"]
])
print("\n--- TESTING ACTIVITY REPLACEMENT ---")

manager.reset_scenario()

manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="activity"
)

result = manager.current_scenario[
    (manager.current_scenario["year"] == 2) &
    (manager.current_scenario["division"] == "B") &
    (manager.current_scenario["day"] == "MON") &
    (manager.current_scenario["time_slot"] == "9:00 - 9:55")
]

print(result[["subject", "time_slot", "classroom", "entry_type"]])
print("\n--- TESTING FREE SLOT REPLACEMENT ---")

manager.reset_scenario()

manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="free"
)

result = manager.current_scenario[
    (manager.current_scenario["year"] == 2) &
    (manager.current_scenario["division"] == "B") &
    (manager.current_scenario["day"] == "MON") &
    (manager.current_scenario["time_slot"] == "9:00 - 9:55")
]

print("Remaining matching entries:", len(result))
print("\n--- TESTING SUBJECT REPLACEMENT ---")

manager.reset_scenario()

manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="subject",
    replacement_subject="Python Programming"
)

result = manager.current_scenario[
    (manager.current_scenario["year"] == 2) &
    (manager.current_scenario["division"] == "B") &
    (manager.current_scenario["day"] == "MON") &
    (manager.current_scenario["time_slot"] == "9:00 - 9:55")
]

print(result[["subject", "time_slot", "classroom", "faculty", "entry_type"]])

# ==================================================
# TESTING INVALID CANCELLATION REQUESTS
# ==================================================

print("\n--- TESTING INVALID REPLACEMENT TYPE ---")

manager.reset_scenario()

original_count = len(manager.current_scenario)

result = manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="invalid_type"
)

print("Operation accepted:", result)
print("Original timetable records:", original_count)
print("Current timetable records:", len(manager.current_scenario))

# Verify original class still exists
print(
    "Original class still exists:",
    not manager.find_class(
        2, "B", "MON", "9:00 - 9:55", "DBMS:SAC:401"
    ).empty
)


print("\n--- TESTING SUBJECT WITHOUT SUBJECT NAME ---")

manager.reset_scenario()

original_count = len(manager.current_scenario)

result = manager.cancel_class(
    year=2,
    division="B",
    day="MON",
    time_slot="9:00 - 9:55",
    entry="DBMS:SAC:401",
    replacement_type="subject"
)

print("Operation accepted:", result)
print("Original timetable records:", original_count)
print("Current timetable records:", len(manager.current_scenario))

print(
    "Original class still exists:",
    not manager.find_class(
        2, "B", "MON", "9:00 - 9:55", "DBMS:SAC:401"
    ).empty
)

# ==================================================
# TESTING LAB SESSION CANCELLATION
# ==================================================

print("\n--- TESTING LAB SESSION CANCELLATION ---")

manager.reset_scenario()

original_count = len(manager.current_scenario)

result = manager.cancel_lab_session(
    year=2,
    division="B",
    day="MON",
    subject="DSL",
    batch="B1"
)

print("Operation accepted:", result)
print("Original timetable records:", original_count)
print("Current timetable records:", len(manager.current_scenario))

remaining_lab = manager.find_lab_session(
    2, "B", "MON", "DSL", "B1"
)

print("Remaining lab records:", 
      0 if remaining_lab is None else len(remaining_lab))


# ==================================================
# TESTING LAB CANCELLATION ROLLBACK
# ==================================================

print("\n--- TESTING LAB CANCELLATION ROLLBACK ---")

manager.reset_scenario()

original_count = len(manager.current_scenario)

original_lab = manager.find_lab_session(
    2, "B", "MON", "DSL", "B1"
)

print("Original lab periods:", len(original_lab))

# Temporarily simulate validation failure
original_validate = manager.validate_scenario

manager.validate_scenario = lambda assignments=None: {
    "is_valid": False,
    "results": {}
}

result = manager.cancel_lab_session(
    year=2,
    division="B",
    day="MON",
    subject="DSL",
    batch="B1"
)

# Restore the original validation method
manager.validate_scenario = original_validate

remaining_lab = manager.find_lab_session(
    2, "B", "MON", "DSL", "B1"
)

print("Operation accepted:", result)
print("Original timetable records:", original_count)
print("Current timetable records:", len(manager.current_scenario))
print(
    "Remaining lab periods:",
    0 if remaining_lab is None else len(remaining_lab)
)

# ==================================================
# TESTING SCENARIO SAVING
# ==================================================

print("\n--- TESTING SCENARIO SAVING ---")

manager.reset_scenario()

result = manager.save_scenario("save_test_1")

print("Save operation result:", result)

if result is not None:
    print("Timetable file exists:", os.path.exists(result[0]))
    print("Assignments file exists:", os.path.exists(result[1]))


# ==================================================
# TESTING DUPLICATE SCENARIO NAME
# ==================================================

print("\n--- TESTING DUPLICATE SCENARIO NAME ---")

manager.reset_scenario()

result = manager.save_scenario("save_test_1")

print("Save operation result:", result)

print(
    "Existing timetable file preserved:",
    os.path.exists("scenario_engine/scenarios/save_test_1.csv")
)

print(
    "Existing assignments file preserved:",
    os.path.exists(
        "scenario_engine/scenarios/save_test_1_student_assignments.csv"
    )
)
# ==========================================
# TESTING INVALID SCENARIO NAMES
# ==========================================

print("\n--- TESTING INVALID SCENARIO NAMES ---")

manager.reset_scenario()

invalid_names = [
    "",
    "test/scenario",
    " test "
]

for name in invalid_names:

    print("\nTesting name:", repr(name))

    result = manager.save_scenario(name)

    print("Save operation result:", result)