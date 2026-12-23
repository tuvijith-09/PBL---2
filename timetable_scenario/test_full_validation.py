from scenario_engine.scenario_manager import ScenarioManager


manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# --------------------------------------------------
# TEST SAVING A VALID SCENARIO
# --------------------------------------------------

print("\nTesting valid scenario saving...")

result = manager.save_scenario("valid_test")


# --------------------------------------------------
# CHECK FINAL RESULT
# --------------------------------------------------

print("\n========== FINAL RESULT ==========")

if result is not None:

    timetable_path, assignments_path = result

    print("SUCCESS: Valid scenario saved!")

    print("Timetable file:", timetable_path)
    print("Student assignments file:", assignments_path)

else:

    print("ERROR: Valid scenario could not be saved!")