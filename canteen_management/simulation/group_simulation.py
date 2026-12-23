
import pandas as pd
import random
import os
import sys

# =========================================
# CONFIGURATION
# =========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

MAX_ARRIVAL_DIFFERENCE = 120  # 2 minutes in seconds
MAX_GROUP_SIZE = 5

GROUP_SIZE_PROBABILITIES = {
    1: 0.40,
    2: 0.25,
    3: 0.20,
    4: 0.10,
    5: 0.05
}

RANDOM_SEED = 42


# =========================================
# TIME CONVERSION
# =========================================

def convert_to_seconds(time_value):

    return pd.to_timedelta(str(time_value)).total_seconds()


# =========================================
# GROUP SIMULATION
# =========================================

def create_groups(day):

    visitor_file = os.path.join(
        OUTPUT_DIR, f"visitors_{day}.csv"
    )

    arrival_file = os.path.join(
        OUTPUT_DIR, f"arrivals_{day}.csv"
    )

    if not os.path.exists(visitor_file):
        raise FileNotFoundError(
            f"Visitor file not found: {visitor_file}"
        )

    if not os.path.exists(arrival_file):
        raise FileNotFoundError(
            f"Arrival file not found: {arrival_file}"
        )

    visitors = pd.read_csv(visitor_file)
    arrivals = pd.read_csv(arrival_file)

    # Validate required columns
    required_visitor = {"student_id"}
    required_arrival = {"student_id", "arrival_time"}

    if not required_visitor.issubset(visitors.columns):
        raise ValueError("Visitor CSV must contain student_id.")

    if not required_arrival.issubset(arrivals.columns):
        raise ValueError(
            "Arrival CSV must contain student_id and arrival_time."
        )

    if visitors["student_id"].duplicated().any():
        raise ValueError("Duplicate student IDs in visitor data.")

    if arrivals["student_id"].duplicated().any():
        raise ValueError("Duplicate student IDs in arrival data.")

    # Match visitors with their arrival times
    students = visitors.merge(
        arrivals[["student_id", "arrival_time"]],
        on="student_id",
        how="left",
        validate="one_to_one"
    )

    if students["arrival_time"].isna().any():
        missing = students["student_id"][
            students["arrival_time"].isna()
        ].tolist()

        raise ValueError(
            f"Arrival times missing for students: {missing}"
        )

    # Convert arrival times to seconds
    students["arrival_seconds"] = students[
        "arrival_time"
    ].apply(convert_to_seconds)

    # Sort by arrival time
    students = students.sort_values(
        "arrival_seconds"
    ).reset_index(drop=True)

    # Day-specific reproducible random seed
    day_seed = RANDOM_SEED + sum(ord(char) for char in day)
    rng = random.Random(day_seed)

    groups = []
    group_id = 1
    index = 0

    # -------------------------------------
    # Form groups using arrival-time window
    # -------------------------------------

    while index < len(students):

        first_student_time = students.loc[
            index, "arrival_seconds"
        ]

        # Find students arriving within 2 minutes
        candidates = []

        for position in range(index, len(students)):

            arrival_difference = (
                students.loc[position, "arrival_seconds"]
                - first_student_time
            )

            if arrival_difference > MAX_ARRIVAL_DIFFERENCE:
                break

            candidates.append(position)

        # Determine feasible group sizes
        feasible_sizes = [
            size for size in GROUP_SIZE_PROBABILITIES
            if size <= len(candidates)
            and size <= MAX_GROUP_SIZE
        ]

        weights = [
            GROUP_SIZE_PROBABILITIES[size]
            for size in feasible_sizes
        ]

        selected_size = rng.choices(
            feasible_sizes,
            weights=weights,
            k=1
        )[0]

        # Select consecutive students in arrival order
        selected_positions = candidates[:selected_size]

        members = students.iloc[selected_positions]

        # First member becomes representative
        representative_id = members.iloc[0]["student_id"]

        for _, member in members.iterrows():

            groups.append({

                "group_id": group_id,

                "student_id": member["student_id"],

                "arrival_time": member["arrival_time"],

                "group_size": selected_size,

                "is_individual": selected_size == 1,

                "is_order_representative":
                    member["student_id"] == representative_id

            })

        group_id += 1
        index += selected_size

    # -------------------------------------
    # Save results
    # -------------------------------------

    result = pd.DataFrame(groups)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    output_file = os.path.join(
        OUTPUT_DIR, f"groups_{day}.csv"
    )

    result.to_csv(output_file, index=False)

    # -------------------------------------
    # Display summary
    # -------------------------------------

    unique_groups = result.drop_duplicates("group_id")

    print("\n========== GROUP SIMULATION ==========")

    print("Day:", day)

    print("Total visiting students:", len(result))

    print("Total groups:", len(unique_groups))

    print(
        "Individual visitors:",
        unique_groups["is_individual"].sum()
    )

    print(
        "Students in groups:",
        len(result) - unique_groups["is_individual"].sum()
    )

    print(
        "Order representatives:",
        result["is_order_representative"].sum()
    )

    print("\nGroup size distribution:")

    print(
        unique_groups["group_size"]
        .value_counts()
        .sort_index()
    )

    print("\nSaved group data to:", output_file)


# =========================================
# MAIN
# =========================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python canteen_management/group_simulation.py DAY"
        )

        sys.exit(1)

    day = sys.argv[1].upper()

    valid_days = ["MON", "TUE", "WED", "THU", "FRI", "SAT"]

    if day not in valid_days:
        print("Invalid day. Use MON, TUE, WED, THU, FRI or SAT.")
        sys.exit(1)

    create_groups(day)
