
import os
import sys
import heapq
import argparse
import pandas as pd

# --------------------------------------------------
# 1. PATHS AND IMPORTS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMULATION_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

sys.path.insert(0, BASE_DIR)
sys.path.insert(0, SIMULATION_DIR)

from queue_config import FOOD_COUNTER
from food_preparation_config import get_worker_allocation

from food_preparation_simulation import (
    load_orders,
    simulate_shared_preparation,
    simulate_ready_food,
    NOODLES_BASE_TIME,
    NOODLES_PER_PORTION_TIME,
    FRIED_RICE_BASE_TIME,
    FRIED_RICE_PER_PORTION_TIME,
    READY_TO_SERVE_ITEMS
)


# --------------------------------------------------
# 2. TIME UTILITIES
# --------------------------------------------------

def format_time(seconds):
    seconds = int(round(seconds))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining = seconds % 60

    return f"{hours:02d}:{minutes:02d}:{remaining:02d}"


# --------------------------------------------------
# 3. PAYMENT BOOTH SIMULATION
# --------------------------------------------------

def simulate_payment(orders):

    payment_time = FOOD_COUNTER["payment_time_seconds"]
    payment_booths = FOOD_COUNTER["payment_booths"]

    if payment_booths != 1:
        raise ValueError(
            "This model currently supports one payment booth."
        )

    # One payment transaction per unique order ID.
    transactions = (
        orders.groupby("order_id", sort=False)
        .agg(
            group_id=("group_id", "first"),
            order_type=("order_type", "first"),
            representative_id=("representative_id", "first"),
            group_size=("group_size", "first"),
            arrival_seconds=("arrival_seconds", "first")
        )
        .reset_index()
    )

    payment_free_at = 0
    results = []

    transactions = transactions.sort_values(
        "arrival_seconds",
        kind="stable"
    )

    for transaction in transactions.to_dict("records"):

        arrival = transaction["arrival_seconds"]

        payment_start = max(
            arrival,
            payment_free_at
        )

        payment_completion = (
            payment_start + payment_time
        )

        payment_wait = payment_start - arrival

        payment_free_at = payment_completion

        results.append({
            **transaction,
            "payment_start_seconds": payment_start,
            "payment_completion_seconds": payment_completion,
            "payment_wait_seconds": payment_wait,
            "payment_start": format_time(payment_start),
            "payment_completion": format_time(payment_completion)
        })

    return pd.DataFrame(results)


# --------------------------------------------------
# 4. COMPLETE FOOD PREPARATION
# --------------------------------------------------

def prepare_food(orders, payments, worker_count):

    allocation = get_worker_allocation(worker_count)

    payment_lookup = payments.set_index(
        "order_id"
    )["payment_completion_seconds"].to_dict()

    food_orders = orders.copy()

    # Preserve original arrival time.
    food_orders["original_arrival_seconds"] = (
        food_orders["arrival_seconds"]
    )

    # Food preparation becomes eligible after payment.
    food_orders["arrival_seconds"] = (
        food_orders["order_id"].map(payment_lookup)
    )

    completed_orders = []

    # Noodles worker
    noodles = food_orders[
        food_orders["food_item"].isin([
            "NOODLES VEG",
            "NOODLES NON-VEG"
        ])
    ]

    noodles_results, _ = simulate_shared_preparation(
        noodles,
        "NOODLES_WORKER",
        "NOODLES",
        NOODLES_BASE_TIME,
        NOODLES_PER_PORTION_TIME
    )

    completed_orders.extend(noodles_results)

    # Fried rice worker
    fried_rice = food_orders[
        food_orders["food_item"].isin([
            "FRIED RICE VEG",
            "FRIED RICE NON-VEG"
        ])
    ]

    rice_results, _ = simulate_shared_preparation(
        fried_rice,
        "FRIED_RICE_WORKER",
        "FRIED RICE",
        FRIED_RICE_BASE_TIME,
        FRIED_RICE_PER_PORTION_TIME
    )

    completed_orders.extend(rice_results)

    # Ready-to-serve workers
    ready_food = food_orders[
        food_orders["food_item"].isin(
            READY_TO_SERVE_ITEMS
        )
    ]

    ready_results = simulate_ready_food(
        ready_food,
        allocation["ready_food_serving"]
    )

    completed_orders.extend(ready_results)

    result_df = pd.DataFrame(completed_orders)

    if result_df.empty:
        raise ValueError("No food orders were processed.")

    # Restore original arrival and payment information.
    result_df = result_df.merge(
        payments[[
            "order_id",
            "payment_start_seconds",
            "payment_completion_seconds",
            "payment_wait_seconds",
            "payment_start",
            "payment_completion"
        ]],
        on="order_id",
        how="left"
    )

    # Convert completion time into numeric seconds.
    result_df["food_ready_seconds"] = (
        result_df["completion_time"].apply(
            lambda value: pd.to_timedelta(
                value
            ).total_seconds()
        )
    )

    # Time from payment completion until food is ready.
    result_df["preparation_wait_seconds"] = (
        result_df["food_ready_seconds"]
        - result_df["payment_completion_seconds"]
    )

    # Total customer wait from arrival until complete food is ready.
    result_df["total_customer_wait_seconds"] = (
        result_df["food_ready_seconds"]
        - result_df["original_arrival_seconds"]
    )

    return result_df


# --------------------------------------------------
# 5. COMPLETE ORDER COLLECTION
# --------------------------------------------------

def calculate_group_collection(food_results):

    # One group/order leaves only when its last food item is ready.
    groups = (
        food_results.groupby(
            ["order_id", "group_id"],
            sort=False
        )
        .agg(
            order_type=("order_type", "first"),
            representative_id=("representative_id", "first"),
            group_size=("group_size", "first"),
            arrival_seconds=("original_arrival_seconds", "first"),
            payment_completion_seconds=(
                "payment_completion_seconds", "first"
            ),
            last_food_ready_seconds=("food_ready_seconds", "max"),
            food_item_count=("food_item", "count"),
            total_quantity=("quantity", "sum")
        )
        .reset_index()
    )

    groups["collection_wait_seconds"] = (
        groups["last_food_ready_seconds"]
        - groups["payment_completion_seconds"]
    )

    groups["total_customer_wait_seconds"] = (
        groups["last_food_ready_seconds"]
        - groups["arrival_seconds"]
    )

    groups["collection_start"] = groups[
        "payment_completion_seconds"
    ].apply(format_time)

    groups["complete_order_ready"] = groups[
        "last_food_ready_seconds"
    ].apply(format_time)

    return groups


# --------------------------------------------------
# 6. COLLECTION AREA CROWD
# --------------------------------------------------

def calculate_collection_crowd(groups):

    events = []

    for group in groups.to_dict("records"):

        start = group["payment_completion_seconds"]
        end = group["last_food_ready_seconds"]

        if end > start:
            events.append((start, 1))
            events.append((end, -1))

    if not events:
        return {
            "maximum_waiting_groups": 0,
            "average_waiting_groups": 0
        }

    # At the same timestamp, process departures first.
    events.sort(
        key=lambda event: (event[0], event[1])
    )

    current_crowd = 0
    maximum_crowd = 0
    previous_time = events[0][0]

    crowd_area = 0
    total_time = 0

    for event_time, change in events:

        interval = event_time - previous_time

        crowd_area += current_crowd * interval
        total_time += interval

        current_crowd += change

        maximum_crowd = max(
            maximum_crowd,
            current_crowd
        )

        previous_time = event_time

    average_crowd = (
        crowd_area / total_time
        if total_time > 0
        else 0
    )

    return {
        "maximum_waiting_groups": maximum_crowd,
        "average_waiting_groups": round(
            average_crowd, 2
        )
    }


# --------------------------------------------------
# 7. COMPLETE INTEGRATED SIMULATION
# --------------------------------------------------

def run_integrated_simulation(day, worker_count):

    print("\n========== INTEGRATED CANTEEN SIMULATION ==========")
    print("Day:", day)
    print("Preparation workers:", worker_count)

    # Load original orders.
    orders = load_orders(day)

    print("Food order lines:", len(orders))
    print("Total portions:", int(orders["quantity"].sum()))

    # Payment stage.
    payments = simulate_payment(orders)

    # Preparation stage.
    food_results = prepare_food(
        orders,
        payments,
        worker_count
    )

    # Complete order collection.
    groups = calculate_group_collection(
        food_results
    )

    crowd = calculate_collection_crowd(
        groups
    )

    # --------------------------------------------------
    # SAVE SEPARATE OUTPUT FILES
    # --------------------------------------------------

    payment_file = os.path.join(
        OUTPUT_DIR,
        f"integrated_payment_{day}.csv"
    )

    food_file = os.path.join(
        OUTPUT_DIR,
        f"integrated_food_{day}_{worker_count}workers.csv"
    )

    group_file = os.path.join(
        OUTPUT_DIR,
        f"integrated_groups_{day}_{worker_count}workers.csv"
    )

    summary_file = os.path.join(
        OUTPUT_DIR,
        f"integrated_summary_{day}_{worker_count}workers.csv"
    )

    payments.to_csv(payment_file, index=False)
    food_results.to_csv(food_file, index=False)
    groups.to_csv(group_file, index=False)

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    summary = {
        "day": day,
        "worker_count": worker_count,
        "total_orders": len(payments),
        "total_food_lines": len(food_results),
        "total_portions": int(food_results["quantity"].sum()),

        "average_payment_wait_seconds": round(
            payments["payment_wait_seconds"].mean(), 2
        ),

        "maximum_payment_wait_seconds": round(
            payments["payment_wait_seconds"].max(), 2
        ),

        "average_preparation_wait_seconds": round(
            food_results["preparation_wait_seconds"].mean(), 2
        ),

        "average_collection_wait_seconds": round(
            groups["collection_wait_seconds"].mean(), 2
        ),

        "average_total_customer_wait_seconds": round(
            groups["total_customer_wait_seconds"].mean(), 2
        ),

        "maximum_total_customer_wait_seconds": round(
            groups["total_customer_wait_seconds"].max(), 2
        ),

        **crowd
    }

    pd.DataFrame([summary]).to_csv(
        summary_file,
        index=False
    )

    print("\n========== INTEGRATED RESULTS ==========")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nSaved files:")
    print(payment_file)
    print(food_file)
    print(group_file)
    print(summary_file)


# --------------------------------------------------
# 8. MAIN
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "day",
        choices=["MON", "TUE", "WED", "THU", "FRI", "SAT"]
    )

    parser.add_argument(
        "workers",
        type=int,
        choices=[7, 8]
    )

    args = parser.parse_args()

    run_integrated_simulation(
        args.day,
        args.workers
    )
