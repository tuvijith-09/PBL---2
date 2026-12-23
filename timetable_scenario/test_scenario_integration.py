
from scenario_engine.scenario_manager import ScenarioManager


# Load Scenario Manager
manager = ScenarioManager(
    "timetable/all_divisions_structured.csv"
)

# Save an unchanged scenario first.
# This tests integration without modifying any classes.
manager.save_scenario("integration_test")
