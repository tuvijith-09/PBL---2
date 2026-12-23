
# Queue simulation configuration

# ---------------------------------
# FOOD COUNTER
# ---------------------------------

FOOD_COUNTER = {
    "payment_booths": 1,
    "payment_time_seconds": 30,  # Provisional assumption
    "selection_probability": 0.80
}

# ---------------------------------
# OTHER COUNTERS
# ---------------------------------

COUNTERS = {
    "juice": {
        "servers": 1,
        "selection_probability": 0.45,
        "service_time_seconds": 30
    },
    "hot_beverage": {
        "servers": 1,
        "selection_probability": 0.25,
        "service_time_seconds": 40
    }
}

# ---------------------------------
# WORKER SCENARIOS
# ---------------------------------

FOOD_WORKER_SCENARIOS = [7, 8]

# ---------------------------------
# CUSTOMER FLOW
# ---------------------------------

# Students generally wait near the food
# collection counter until their complete
# order is ready.

WAIT_UNTIL_COMPLETE_ORDER = True

RANDOM_SEED = 42
