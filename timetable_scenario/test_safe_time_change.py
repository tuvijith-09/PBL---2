
from scenario_engine.scenario_manager import ScenarioManager

manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# Select the first non-practical class
regular_classes = manager.current_scenario[
    manager.current_scenario["entry_type"].str.lower()
    != "practical"
]

first_class = regular_classes.iloc[0]

print("\n========== ORIGINAL CLASS ==========")
print("Year:", first_class["year"])
print("Division:", first_class["division"])
print("Day:", first_class["day"])
print("Original time:", first_class["time_slot"])
print("Subject:", first_class["subject"])

# Try moving the class to a different time
result = manager.change_time(
    year=first_class["year"],
    division=first_class["division"],
    day=first_class["day"],
    time_slot=first_class["time_slot"],
    entry=first_class["entry"],
    new_time="3:25 - 4:20"
)

print("\n========== TEST RESULT ==========")
print("Change accepted:", result)

print(
    "Current time:",
    manager.current_scenario.loc[
        first_class.name, "time_slot"
    ]
)
