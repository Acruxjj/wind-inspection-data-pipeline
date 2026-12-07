import pandas as pd

from src.data_utils import (
    identify_section
)


# Extract selected inspection sections
def extract_inspections(df, turbine_ids, sections):

    id_column = "Página de Título_ID/Nº Turbina"

    # Check if the ID column exists.
    if id_column not in df.columns:
        raise KeyError(f"ID column not found: {id_column}")

    # Normalize inputs
    if not isinstance(turbine_ids, (list, tuple, set)):
        turbine_ids = [turbine_ids]

    if not isinstance(sections, (list, tuple, set)):
        sections = [sections]

    # Normalize turbine IDs.
    turbine_ids = pd.to_numeric(
        pd.Series(list(turbine_ids)),
        errors="coerce"
    )

    if turbine_ids.isna().any():
        raise ValueError("Invalid turbine ID provided.")

    # Normalize section names
    sections = [str(section).strip().upper() for section in sections]

    invalid_sections = [
        section for section in sections
        if section not in list("ABCDEFGHIJKLMNOPQ")
    ]

    if invalid_sections:
        raise ValueError(f"Invalid sections: {invalid_sections}")

    # Identify selected columns.
    section_columns = [
        column for column in df.columns
        if identify_section(column) in sections
    ]

    # Convert original IDs to numeric values.
    df_ids = pd.to_numeric(df[id_column], errors="coerce")

    # Filter selected turbines.
    mask = df_ids.isin(turbine_ids)

    # Return selected data
    selected_columns = [id_column] + section_columns

    return df.loc[mask, selected_columns].copy()


# Display extracted inspection data.
def display_inspections(data):

    id_column = "Página de Título_ID/Nº Turbina"

    if data.empty:
        print("\nNo inspection data found.")
        return

    for _, turbine in data.iterrows():

        turbine_id = turbine[id_column]

        print(f"\n{'=' * 100}")
        print(f"TURBINE: {turbine_id}")
        print(f"{'=' * 100}")

        for column, value in turbine.items():

            if column == id_column:
                continue

            section = identify_section(column)

            print(f"\n[{section}] {column}")
            print(f"Value: {value}")