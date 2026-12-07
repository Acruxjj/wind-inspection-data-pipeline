from pathlib import Path
import re
import pandas as pd


# Define project paths.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DATA = PROJECT_ROOT / "data" / "raw" / "inspection_original.csv"
PROCESSED_DATA = PROJECT_ROOT / "data" / "processed"


# Load data.
def load_data():

    if not RAW_DATA.exists():
        raise FileNotFoundError(
            f"File not found: {RAW_DATA}"
        )

    df = pd.read_csv(
        RAW_DATA,
        sep=",",
        encoding="utf-8-sig"
    )

    return df


# Identify column sections.
def identify_section(column_name):

    match = re.match(
        r"^([A-Q])\s*[-–]",
        str(column_name)
    )

    if match:
        return match.group(1)

    return None


# Match notes columns with their corresponding primary fields.
def build_notes_column_map(columns):

    notes_map = {}

    for column in columns:

        if not column.endswith("_notes"):
            continue

        base_name = column.removesuffix("_notes").rstrip()

        if base_name in notes_map:
            raise ValueError(
                f"Ambiguous notes columns for field: {base_name}"
            )

        notes_map[base_name] = column

    return notes_map
