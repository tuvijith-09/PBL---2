import pandas as pd
import random
import os

from food_menu import (
    FOOD_MENU,
    FOOD_SELECTION_PROBABILITIES
)

# =========================================
# CONFIGURATION
# =========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STUDENT_FILE = os.path.join(
    BASE_DIR, "..", "virtual_students",
    "virtual_students.csv"
)

OUTPUT_DIR = os.path.join(BASE_DIR, "output")

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR, "food_preferences.csv"
)

RANDOM_SEED = 42


# =========================================
# FOOD PREFERENCE GENERATION
# =========================================

def create_food_preferences():

    students = pd.read_csv(STUDENT_FILE)

    if "student_id" not in students.columns:
        raise ValueError("student_id column is missing.")

    if students["student_id"].duplicated().any():
        raise ValueError("Duplicate student IDs found.")

    if set(FOOD_SELECTION_PROBABILITIES) != set(FOOD_MENU):
        raise ValueError("Menu and probability configuration mismatch.")

    if not abs(sum(FOOD_SELECTION_PROBABILITIES.values()) - 1.0) < 1e-9:
        raise ValueError("Food selection probabilities must total 1.")

    rng = random.Random(RANDOM_SEED)

    preferences = []

    for student_id in students["student_id"]:

        preferred_food = rng.choices(
            FOOD_MENU,
            weights=[
                FOOD_SELECTION_PROBABILITIES[item]
                for item in FOOD_MENU
            ],
            k=1
        )[0]

        preferences.append({
            "student_id": student_id,
            "preferred_food": preferred_food
        })

    result = pd.DataFrame(preferences)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    result.to_csv(OUTPUT_FILE, index=False)

    print("\n========== FOOD PREFERENCE SIMULATION ==========")
    print("Existing students:", len(students))
    print("Students with food preferences:", len(result))
    print("Unique student IDs:", result["student_id"].nunique())

    print("\nFood preference distribution:")
    print(result["preferred_food"].value_counts())

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    create_food_preferences()
