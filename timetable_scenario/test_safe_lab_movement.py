
from scenario_engine.scenario_manager import ScenarioManager

manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# Select a practical session
lab_classes = manager.current_scenario[
    manager.current_scenario["entry_type"].str.lower()
    == "practical"
]

first_lab = lab_classes.iloc[0]

year = first_lab["year"]
division = first_lab["division"]
day = first_lab["day"]
subject = first_lab["subject"]
batch = first_lab["batch"]

print("\n========== ORIGINAL LAB ==========")
print("Year:", year)
print("Division:", division)
print("Day:", day)
print("Subject:", subject)
print("Batch:", batch)

original_lab = manager.find_lab_session(
    year, division, day, subject, batch
)

if original_lab is not None:

    print("\nOriginal periods:")
    print(original_lab["time_slot"].tolist())

    # Attempt to move the lab
    result = manager.move_lab_session(
        year=year,
        division=division,
        day=day,
        subject=subject,
        batch=batch,
        new_first_time_slot="1:35- 2:30"
    )

    print("\n========== TEST RESULT ==========")
    print("Change accepted:", result)

    updated_lab = manager.find_lab_session(
        year, division, day, subject, batch
    )

    if updated_lab is not None:
        print("Current periods:")
        print(updated_lab["time_slot"].tolist())
