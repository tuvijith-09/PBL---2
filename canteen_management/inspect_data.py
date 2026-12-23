
from pathlib import Path
import pandas as pd

# Project's main directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Search for existing CSV and Excel files
for file in PROJECT_DIR.rglob("*"):
    if not file.is_file():
        continue

    if any(part.lower() in {
        "venv", ".venv", "__pycache__", ".git",
        "node_modules"
    } for part in file.parts):
        continue

    if file.suffix.lower() not in [".csv", ".xlsx", ".xls"]:
        continue

    print("\n" + "=" * 60)
    print("FILE:", file.relative_to(PROJECT_DIR))

    try:
        if file.suffix.lower() == ".csv":
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)

        print("\nColumns:")
        print(df.columns.tolist())

        print("\nTotal records:", len(df))

        print("\nData types:")
        print(df.dtypes)

        print("\nFirst 5 records:")
        print(df.head())

    except Exception as e:
        print("Could not read file:", e)
