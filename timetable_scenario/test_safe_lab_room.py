
from scenario_engine.scenario_manager import ScenarioManager

manager = ScenarioManager("timetable/all_divisions_structured.csv")

lab_classes = manager.current_scenario[
    manager.current_scenario["entry_type"].str.lower() == "practical"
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
    print("Original rooms:", original_lab["classroom"].tolist())

    result = manager.change_lab_room(
        year=year,
        division=division,
        day=day,
        subject=subject,
        batch=batch,
        new_room="C05"
    )

    print("\n========== TEST RESULT ==========")
    print("Change accepted:", result)

    updated_lab = manager.find_lab_session(
        year, division, day, subject, batch
    )

    if updated_lab is not None:
        print("Current rooms:", updated_lab["classroom"].tolist())
