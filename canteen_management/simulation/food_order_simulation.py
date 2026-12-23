
import pandas as pd
import random
import os
import sys

# =========================================
# PATH CONFIGURATION
# =========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

OUTPUT_DIR = os.path.join(BASE_DIR, "output")
DATA_DIR = os.path.join(BASE_DIR, "data")

sys.path.insert(0, BASE_DIR)

from food_menu import (
    FOOD_MENU,
    FOOD_SELECTION_PROBABILITIES
)


# =========================================
# SIMULATION CONFIGURATION
# =========================================

RANDOM_SEED = 42

PREFERRED_FOOD_PROBABILITY = 0.60

SECOND_ITEM_PROBABILITY = 0.25
THIRD_ITEM_PROBABILITY = 0.05

DOUBLE_PORTION_PROBABILITY = 0.10


# =========================================
# FOOD SELECTION
# =========================================

def weighted_food_choice(rng, available_items):

    return rng.choices(
        available_items,
        weights=[
            FOOD_SELECTION_PROBABILITIES[item]
            for item in available_items
        ],
        k=1
    )[0]


def generate_student_choices(preferred_food, rng):

    # First food item
    if rng.random() < PREFERRED_FOOD_PROBABILITY:
        first_item = preferred_food
    else:
        alternatives = [
            item for item in FOOD_MENU
            if item != preferred_food
        ]

        first_item = weighted_food_choice(
            rng, alternatives
        )

    selected_items = [first_item]

    # Second food item
    if rng.random() < SECOND_ITEM_PROBABILITY:

        remaining = [
            item for item in FOOD_MENU
            if item not in selected_items
        ]

        selected_items.append(
            weighted_food_choice(rng, remaining)
        )

        # Third item
        if rng.random() < THIRD_ITEM_PROBABILITY:

            remaining = [
                item for item in FOOD_MENU
                if item not in selected_items
            ]

            selected_items.append(
                weighted_food_choice(rng, remaining)
            )

    # Generate quantities
    choices = {}

    for item in selected_items:

        quantity = (
            2 if rng.random() < DOUBLE_PORTION_PROBABILITY
            else 1
        )

        choices[item] = quantity

    return choices


# =========================================
# ORDER SIMULATION
# =========================================

def simulate_orders(day):

    visitor_file = os.path.join(
        OUTPUT_DIR, f"visitors_{day}.csv"
    )

    group_file = os.path.join(
        OUTPUT_DIR, f"groups_{day}.csv"
    )

    preference_file = os.path.join(
        DATA_DIR, "food_preferences.csv"
    )

    required_files = [
        visitor_file,
        group_file,
        preference_file
    ]

    for file in required_files:

        if not os.path.exists(file):
            raise FileNotFoundError(
                f"Required file not found: {file}"
            )

    visitors = pd.read_csv(visitor_file)
    groups = pd.read_csv(group_file)
    preferences = pd.read_csv(preference_file)

    # -------------------------------------
    # Validate input data
    # -------------------------------------

    required_columns = {
        "student_id"
    }

    for name, dataframe in [
        ("Visitors", visitors),
        ("Groups", groups),
        ("Preferences", preferences)
    ]:

        if not required_columns.issubset(dataframe.columns):
            raise ValueError(
                f"{name} file must contain student_id."
            )

        if dataframe["student_id"].duplicated().any():
            raise ValueError(
                f"Duplicate student IDs found in {name}."
            )

    if set(visitors["student_id"]) != set(groups["student_id"]):
        raise ValueError(
            "Visitor and group student IDs do not match."
        )

    if not set(visitors["student_id"]).issubset(
        set(preferences["student_id"])
    ):
        raise ValueError(
            "Food preferences missing for some visitors."
        )

    if not set(preferences["preferred_food"]).issubset(
        set(FOOD_MENU)
    ):
        raise ValueError("Invalid food preference found.")

    if set(FOOD_SELECTION_PROBABILITIES) != set(FOOD_MENU):
        raise ValueError("Menu and probability mismatch.")

    if abs(
        sum(FOOD_SELECTION_PROBABILITIES.values()) - 1.0
    ) > 1e-9:
        raise ValueError(
            "Food selection probabilities must total 1."
        )

    required_group_columns = {
        "student_id",
        "group_id",
        "group_size",
        "is_order_representative",
        "arrival_time"
    }

    if not required_group_columns.issubset(groups.columns):
        raise ValueError(
            "Required group columns are missing."
        )

    # -------------------------------------
    # Merge existing data
    # -------------------------------------

    data = groups.merge(
        preferences[["student_id", "preferred_food"]],
        on="student_id",
        how="left",
        validate="one_to_one"
    )

    if data["preferred_food"].isna().any():
        raise ValueError("Missing food preferences.")

    # -------------------------------------
    # Validate group representatives
    # -------------------------------------

    representative_counts = (
        data.groupby("group_id")["is_order_representative"]
        .sum()
    )

    if not (representative_counts == 1).all():
        raise ValueError(
            "Every group must have exactly one representative."
        )

    actual_group_sizes = data.groupby("group_id").size()

    expected_group_sizes = (
        data.groupby("group_id")["group_size"].first()
    )

    if not actual_group_sizes.equals(expected_group_sizes):
        raise ValueError("Group size mismatch detected.")

    # -------------------------------------
    # Generate individual food choices
    # -------------------------------------

    day_seed = RANDOM_SEED + sum(ord(c) for c in day)
    rng = random.Random(day_seed)

    student_choices = []

    for _, student in data.iterrows():

        choices = generate_student_choices(
            student["preferred_food"],
            rng
        )

        for food_item, quantity in choices.items():

            student_choices.append({
                "student_id": student["student_id"],
                "group_id": student["group_id"],
                "preferred_food": student["preferred_food"],
                "food_item": food_item,
                "quantity": quantity
            })

    choices_df = pd.DataFrame(student_choices)

    # -------------------------------------
    # Combine choices into counter orders
    # -------------------------------------

    orders = []
    order_number = 1

    for group_id, members in data.groupby(
        "group_id", sort=False
    ):

        representative = members[
            members["is_order_representative"].astype(bool)
        ].iloc[0]

        member_choices = choices_df[
            choices_df["group_id"] == group_id
        ]

        combined = (
            member_choices.groupby("food_item")["quantity"]
            .sum()
        )

        order_id = f"{day}-ORD-{order_number:03d}"

        for food_item, quantity in combined.items():

            orders.append({
                "order_id": order_id,
                "group_id": group_id,
                "order_type": (
                    "INDIVIDUAL"
                    if len(members) == 1
                    else "GROUP"
                ),
                "representative_id": representative["student_id"],
                "group_size": len(members),
                "order_time": representative["arrival_time"],
                "food_item": food_item,
                "quantity": quantity
            })

        order_number += 1

    # -------------------------------------
    # Save outputs
    # -------------------------------------

    orders_df = pd.DataFrame(orders)

    choices_file = os.path.join(
        OUTPUT_DIR,
        f"student_food_choices_{day}.csv"
    )

    orders_file = os.path.join(
        OUTPUT_DIR,
        f"orders_{day}.csv"
    )

    choices_df.to_csv(choices_file, index=False)
    orders_df.to_csv(orders_file, index=False)

    # -------------------------------------
    # Summary
    # -------------------------------------

    print("\n========== FOOD ORDER SIMULATION ==========")
    print("Day:", day)
    print("Existing visiting students:", len(data))
    print("Total groups:", data["group_id"].nunique())
    print("Total order representatives:", order_number - 1)

    print(
        "Individual food-choice records:",
        len(choices_df)
    )

    print(
        "Different food items ordered:",
        orders_df["food_item"].nunique()
    )

    print("\nFood-wise total quantities:")

    print(
        orders_df.groupby("food_item")["quantity"]
        .sum()
        .sort_values(ascending=False)
    )

    print("\nTotal food portions:", orders_df["quantity"].sum())

    print("\nSaved files:")
    print(choices_file)
    print(orders_file)


# =========================================
# MAIN
# =========================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python canteen_management/"
            "simulation/food_order_simulation.py DAY"
        )

        sys.exit(1)

    day = sys.argv[1].upper()

    valid_days = [
        "MON", "TUE", "WED",
        "THU", "FRI", "SAT"
    ]

    if day not in valid_days:
        print("Invalid day.")
        sys.exit(1)

    simulate_orders(day)
