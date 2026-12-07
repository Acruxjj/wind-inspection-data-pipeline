import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section
)


# Define inspection metadata.
METADATA_COLUMNS = [
    "Página de Título_ID/Nº Turbina",
    "Página de Título_Realizado em",
    "Página de Título_Realizado em_notes",
    "start",
    "lastUpdate",
    "completed",
    "score",
    "totalScore"
]


# Create inspections dataset.
def create_inspections_dataset(df):

    # Check metadata columns.
    missing_columns = [
        column for column in METADATA_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise KeyError(
            f"Missing metadata columns: {missing_columns}"
        )

    # Select metadata and sections A-B.
    selected_columns = [
        column for column in df.columns
        if column in METADATA_COLUMNS
        or identify_section(column) in ["A", "B"]
    ]

    inspections = df[selected_columns].copy()

    # Sort inspections by turbine ID.
    id_column = "Página de Título_ID/Nº Turbina"

    inspections = inspections.sort_values(
        by=id_column,
        key=lambda column: pd.to_numeric(column, errors="raise"),
        ignore_index=True
    )

    return inspections


# Run transformation pipeline.
def main():

    df = load_data()

    inspections = create_inspections_dataset(df)

    print("\nInspections Dataset")
    print(f"Rows: {inspections.shape[0]}")
    print(f"Columns: {inspections.shape[1]}")

    # Create output directory.
    PROCESSED_DATA.mkdir(parents=True, exist_ok=True)

    # Save inspections dataset.
    output_file = PROCESSED_DATA / "Inspections.csv"

    inspections.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nInspections dataset saved to: {output_file}")


if __name__ == "__main__":
    main()