
import os
import sys
import heapq
import pandas as pd

# --------------------------------------------------
# 1. PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

sys.path.insert(0, BASE_DIR)

from food_preparation_config import (
    ACTIVE_WORKER_COUNT,
    get_worker_allocation,
    BATCHABLE_ITEMS,
    BATCH_JOIN_WINDOW_SECONDS,
    BATCH_JOINING_ENABLED,
    READY_TO_SERVE_ITEMS
)

# --------------------------------------------------
# 2. PROVISIONAL SERVICE-TIME ASSUMPTIONS
# --------------------------------------------------

# These timings are assumptions, not measured timings.

NOODLES_BASE_TIME = 180
NOODLES_PER_PORTION_TIME = 15

FRIED_RICE_BASE_TIME = 180
FRIED_RICE_PER_PORTION_TIME = 15

READY_FOOD_BASE_TIME = 10
READY_FOOD_PER_PORTION_TIME = 5

# --------------------------------------------------
# 3. TIME CONVERSION
# --------------------------------------------------

def convert_order_time(value):

    if pd.isna(value):
        raise ValueError("Order time cannot be empty.")

    if isinstance(value, (int, float)):
        return float(value)

    return pd.to_timedelta(str(value)).total_seconds()


def format_time(seconds):

    seconds = int(round(seconds))

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining = seconds % 60

    return f"{hours:02d}:{minutes:02d}:{remaining:02d}"


# --------------------------------------------------
# 4. INPUT VALIDATION
# --------------------------------------------------

def load_orders(day):

    file_path = os.path.join(
        OUTPUT_DIR,
        f"orders_{day}.csv"
    )

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Orders file not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    required_columns = [
        "order_id",
        "group_id",
        "order_type",
        "representative_id",
        "group_size",
        "order_time",
        "food_item",
        "quantity"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in orders file: {missing}"
        )

    if df[required_columns].isnull().any().any():
        raise ValueError(
            "Orders file contains missing values."
        )

    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="raise"
    )

    if (df["quantity"] <= 0).any():
        raise ValueError(
            "Food quantities must be positive."
        )

    if not (df["quantity"] % 1 == 0).all():
        raise ValueError(
            "Food quantities must be whole numbers."
        )

    df["quantity"] = df["quantity"].astype(int)

    df["food_item"] = df["food_item"].astype(str).str.strip()

    valid_items = set(
        BATCHABLE_ITEMS + READY_TO_SERVE_ITEMS
    )

    if not set(df["food_item"]).issubset(valid_items):
        raise ValueError(
            "Unknown food item found in orders."
        )

    df["arrival_seconds"] = df["order_time"].apply(
        convert_order_time
    )

    return df.sort_values(
        "arrival_seconds",
        kind="stable"
    ).reset_index(drop=True)


# --------------------------------------------------
# 5. SHARED NOODLES / FRIED RICE PREPARATION
# --------------------------------------------------

def simulate_shared_preparation(
    df,
    worker_name,
    food_category,
    base_time,
    per_portion_time
):

    pending = df.to_dict("records")

    pending.sort(
        key=lambda x: x["arrival_seconds"]
    )

    worker_free_at = 0

    completed_orders = []
    batches = []

    batch_number = 0

    while pending:

        first_order = pending.pop(0)

        # Worker starts when available.
        start_time = max(
            first_order["arrival_seconds"],
            worker_free_at
        )

        batch_number += 1

        batch_orders = [first_order]

        # Veg and non-veg variants share the same station.
        # Orders arriving within the joining window
        # can be included in the current batch.

        eligible_orders = []
        remaining_orders = []

        for order in pending:

            can_join = (
                BATCH_JOINING_ENABLED
                and order["arrival_seconds"]
                <= start_time + BATCH_JOIN_WINDOW_SECONDS
            )

            if can_join:
                eligible_orders.append(order)
            else:
                remaining_orders.append(order)

        batch_orders.extend(eligible_orders)

        pending = remaining_orders

        # Keep veg and non-veg quantities separate.

        veg_quantity = sum(
            order["quantity"]
            for order in batch_orders
            if order["food_item"] == f"{food_category} VEG"
        )

        non_veg_quantity = sum(
            order["quantity"]
            for order in batch_orders
            if order["food_item"] == f"{food_category} NON-VEG"
        )

        total_quantity = veg_quantity + non_veg_quantity

        preparation_time = (
            base_time
            + total_quantity * per_portion_time
        )

        completion_time = start_time + preparation_time

        worker_free_at = completion_time

        batch_id = f"{worker_name}_{batch_number}"

        # Batch summary

        batches.append({

            "batch_id": batch_id,
            "worker": worker_name,
            "food_category": food_category,

            "number_of_orders": len(batch_orders),

            "veg_quantity": veg_quantity,
            "non_veg_quantity": non_veg_quantity,
            "total_quantity": total_quantity,

            "batch_start": format_time(start_time),
            "batch_completion": format_time(completion_time),

            "preparation_seconds": preparation_time
        })

        # Individual order results

        for order in batch_orders:

            arrival_time = order["arrival_seconds"]

            # An order cannot begin receiving preparation
            # before it arrives or before the shared batch starts.
            order_preparation_start = max(
                start_time,
                arrival_time
            )

            queue_wait = max(
                0,
                start_time - arrival_time
            )

            # All orders in this shared batch become ready
            # together. Each order's waiting time is measured
            # from its own arrival time.
            total_wait = max(
                0,
                completion_time - arrival_time
            )

            # Individual preparation time is the remaining
            # batch preparation time after this order arrives.
            individual_preparation_time = max(
                0,
                completion_time - order_preparation_start
            )

            completed_orders.append({

                **order,

                "assigned_worker": worker_name,
                "batch_id": batch_id,

                "batch_food_category": food_category,

                "service_start": format_time(
                    order_preparation_start
                ),
                "completion_time": format_time(completion_time),

                "queue_wait_seconds": queue_wait,

                "food_ready_wait_seconds": total_wait,

                # Main waiting metric means
                # order placement until food is ready.
                "waiting_seconds": total_wait,

                "preparation_seconds": individual_preparation_time
            })

    return completed_orders, batches


# --------------------------------------------------
# 6. READY-MADE FOOD SERVING WORKERS
# --------------------------------------------------

def simulate_ready_food(df, number_of_workers):

    if number_of_workers <= 0 and not df.empty:
        raise ValueError(
            "No workers available for ready-food serving."
        )

    workers = [
        (0, f"SERVING_{i + 1}")
        for i in range(number_of_workers)
    ]

    heapq.heapify(workers)

    completed_orders = []

    df = df.sort_values(
        "arrival_seconds",
        kind="stable"
    )

    for order in df.to_dict("records"):

        worker_free_at, worker_name = heapq.heappop(
            workers
        )

        start_time = max(
            order["arrival_seconds"],
            worker_free_at
        )

        quantity = int(order["quantity"])

        service_time = (
            READY_FOOD_BASE_TIME
            + quantity * READY_FOOD_PER_PORTION_TIME
        )

        completion_time = start_time + service_time

        queue_wait = max(
            0,
            start_time - order["arrival_seconds"]
        )

        total_wait = max(
            0,
            completion_time - order["arrival_seconds"]
        )

        completed_orders.append({

            **order,

            "assigned_worker": worker_name,
            "batch_id": None,

            "service_start": format_time(start_time),
            "completion_time": format_time(completion_time),

            "queue_wait_seconds": queue_wait,
            "food_ready_wait_seconds": total_wait,

            "waiting_seconds": total_wait,

            "preparation_seconds": service_time
        })

        heapq.heappush(
            workers,
            (completion_time, worker_name)
        )

    return completed_orders


# --------------------------------------------------
# 7. COMPLETE FOOD PREPARATION SIMULATION
# --------------------------------------------------

def run_simulation(day, worker_count):

    print(
        "\n========== FOOD PREPARATION SIMULATION =========="
    )

    print(f"Day: {day}")

    allocation = get_worker_allocation(worker_count)

    print("\nWorker allocation:")

    for role, count in allocation.items():
        print(f"{role}: {count}")

    orders = load_orders(day)

    print("\nTotal order lines:", len(orders))

    print(
        "Total food portions:",
        int(orders["quantity"].sum())
    )

    completed_orders = []
    all_batches = []

    # --------------------------------------------------
    # NOODLES WORKER
    # --------------------------------------------------

    noodles = orders[
        orders["food_item"].isin([
            "NOODLES VEG",
            "NOODLES NON-VEG"
        ])
    ]

    noodles_results, noodles_batches = (
        simulate_shared_preparation(
            noodles,
            "NOODLES_WORKER",
            "NOODLES",
            NOODLES_BASE_TIME,
            NOODLES_PER_PORTION_TIME
        )
    )

    completed_orders.extend(noodles_results)
    all_batches.extend(noodles_batches)

    # --------------------------------------------------
    # FRIED RICE WORKER
    # --------------------------------------------------

    fried_rice = orders[
        orders["food_item"].isin([
            "FRIED RICE VEG",
            "FRIED RICE NON-VEG"
        ])
    ]

    rice_results, rice_batches = (
        simulate_shared_preparation(
            fried_rice,
            "FRIED_RICE_WORKER",
            "FRIED RICE",
            FRIED_RICE_BASE_TIME,
            FRIED_RICE_PER_PORTION_TIME
        )
    )

    completed_orders.extend(rice_results)
    all_batches.extend(rice_batches)

    # --------------------------------------------------
    # READY-TO-SERVE FOOD
    # --------------------------------------------------

    ready_food = orders[
        orders["food_item"].isin(
            READY_TO_SERVE_ITEMS
        )
    ]

    ready_results = simulate_ready_food(
        ready_food,
        allocation["ready_food_serving"]
    )

    completed_orders.extend(ready_results)

    # --------------------------------------------------
    # 8. SAVE RESULTS
    # --------------------------------------------------

    result_df = pd.DataFrame(completed_orders)

    result_df = result_df.sort_values(
        "arrival_seconds",
        kind="stable"
    ).reset_index(drop=True)

    batch_df = pd.DataFrame(all_batches)

    preparation_file = os.path.join(
        OUTPUT_DIR,
        f"food_preparation_{day}_{worker_count}workers.csv"
    )

    batch_file = os.path.join(
        OUTPUT_DIR,
        f"food_batches_{day}_{worker_count}workers.csv"
    )

    result_df.to_csv(
        preparation_file,
        index=False
    )

    batch_df.to_csv(
        batch_file,
        index=False
    )

    # --------------------------------------------------
    # 9. SUMMARY
    # --------------------------------------------------

    print("\n========== PREPARATION RESULTS ==========")

    print("Orders processed:", len(result_df))

    print(
        "Food portions processed:",
        int(result_df["quantity"].sum())
    )

    print("Preparation batches:", len(batch_df))

    if not result_df.empty:

        print(
            "\nAverage queue waiting time:",
            round(result_df["queue_wait_seconds"].mean(), 2),
            "seconds"
        )

        print(
            "Average time until food is ready:",
            round(result_df["food_ready_wait_seconds"].mean(), 2),
            "seconds"
        )

        print(
            "Maximum time until food is ready:",
            round(result_df["food_ready_wait_seconds"].max(), 2),
            "seconds"
        )

    print(
        "\nSaved preparation results:",
        preparation_file
    )

    print(
        "Saved batch results:",
        batch_file
    )


# --------------------------------------------------
# 10. MAIN
# --------------------------------------------------

if __name__ == "__main__":

    if len(sys.argv) < 2:

        print(
            "Usage: python food_preparation_simulation.py MON [7|8]"
        )

        sys.exit(1)

    day = sys.argv[1].upper()

    valid_days = [
        "MON", "TUE", "WED",
        "THU", "FRI", "SAT"
    ]

    if day not in valid_days:
        raise ValueError("Invalid day.")

    worker_count = (
        int(sys.argv[2])
        if len(sys.argv) >= 3
        else ACTIVE_WORKER_COUNT
    )

    run_simulation(day, worker_count)
