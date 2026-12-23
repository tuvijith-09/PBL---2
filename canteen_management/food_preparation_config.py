
# Food Preparation Configuration
# Canteen Management Module

# --------------------------------------------------
# 1. WORKER CONFIGURATION
# --------------------------------------------------

# These are provisional staffing scenarios.
WORKER_SCENARIOS = [7, 8]

# Initial scenario for testing.
ACTIVE_WORKER_COUNT = 7

# Dedicated workers for specific food preparation.
NOODLES_WORKERS = 1
FRIED_RICE_WORKERS = 1


def get_worker_allocation(total_workers):
    if total_workers not in WORKER_SCENARIOS:
        raise ValueError("Worker count must be 7 or 8.")

    dedicated_workers = NOODLES_WORKERS + FRIED_RICE_WORKERS

    if total_workers < dedicated_workers:
        raise ValueError("Insufficient workers.")

    return {
        "total_workers": total_workers,
        "noodles": NOODLES_WORKERS,
        "fried_rice": FRIED_RICE_WORKERS,
        "ready_food_serving": total_workers - dedicated_workers
    }


# --------------------------------------------------
# 2. FOOD BATCH CONFIGURATION
# --------------------------------------------------

# These food items have dedicated preparation workers.
BATCHABLE_ITEMS = [
    "NOODLES VEG",
    "NOODLES NON-VEG",
    "FRIED RICE VEG",
    "FRIED RICE NON-VEG"
]

# Same-item orders can join an ongoing batch.
BATCH_JOINING_ENABLED = True

# Provisional joining window after preparation starts.
BATCH_JOIN_WINDOW_SECONDS = 30


# --------------------------------------------------
# 3. READY-MADE FOOD
# --------------------------------------------------

READY_TO_SERVE_ITEMS = [
    "PAV BHAJI",
    "VADA PAV",
    "MINI THALI",
    "SANDWICH",
    "SAMOSA",
    "BURGER",
    "BREAD PATTIES",
    "POHA",
    "MAIN THALI"
]
