import re
import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section,
    build_notes_column_map
)


# Define checklist sections.
CHECKLIST_SECTIONS = list("CDEFGHIJKLMNOPQ")

ID_COLUMN = "Página de Título_ID/Nº Turbina"


# Parse checklist column names.
def parse_checklist_column(column_name):

    # Remove notes suffix.
    base_name = column_name.removesuffix("_notes")

    # Identify section.
    section = identify_section(base_name)

    if section not in CHECKLIST_SECTIONS:
        return None

    # Separate section header from the remaining hierarchy.
    parts = base_name.split("_", 1)

    if len(parts) != 2:
        return None

    section_header, remaining = parts

    # Extract section code, abbreviation, and name.
    section_match = re.match(
        r"^([C-Q])\s*[-–]\s*([A-Z][A-Z0-9]{0,3})\s*[-–]\s*(.*)$",
        section_header
    )

    if not section_match:
        return None

    section_code = section_match.group(1)
    section_abbreviation = section_match.group(2)
    section_name = section_match.group(3).strip()

    # Separate subgroup from item.
    hierarchy_parts = remaining.split("_", 1)

    subgroup = None
    item = hierarchy_parts[0].strip()

    if len(hierarchy_parts) == 2:
        subgroup = hierarchy_parts[0].strip()
        item = hierarchy_parts[1].strip()

    # Identify record type.
    if "Comentário Geral" in item:
        record_type = "general_comment"

    elif "Não conformidades" in item:
        record_type = "other_nonconformity"

    elif subgroup is not None:
        record_type = "checklist_item"

    else:
        record_type = "other_field"

    return {
        "section_code": section_code,
        "section_abbreviation": section_abbreviation,
        "section_name": section_name,
        "subgroup": subgroup,
        "item": item,
        "record_type": record_type
    }


# Create checklist dataset.
def create_checklist_dataset(df):

    # Check turbine ID column.
    if ID_COLUMN not in df.columns:
        raise KeyError(f"ID column not found: {ID_COLUMN}")

    # Identify checklist columns.
    checklist_columns = [
        column for column in df.columns
        if identify_section(column) in CHECKLIST_SECTIONS
        and not column.endswith("_notes")
    ]

    # Match notes columns with their primary fields.
    notes_column_map = build_notes_column_map(df.columns)

    # Validate turbine IDs.
    turbine_ids = pd.to_numeric(
        df[ID_COLUMN],
        errors="coerce"
    )

    if turbine_ids.isna().any():
        raise ValueError("Invalid turbine IDs found.")

    # Sort inspections by turbine ID.
    sorted_df = df.copy()
    sorted_df["_turbine_id"] = turbine_ids

    sorted_df = sorted_df.sort_values(
        by="_turbine_id",
        ignore_index=True
    )

    # Transform checklist records.
    records = []

    for _, turbine in sorted_df.iterrows():

        turbine_id = turbine["_turbine_id"]

        for column in checklist_columns:

            metadata = parse_checklist_column(column)

            if metadata is None:
                raise ValueError(
                    f"Could not parse checklist column: {column}"
                )

            # Retrieve the corresponding notes column.
            notes_column = notes_column_map.get(column.rstrip())

            notes = (
                turbine[notes_column]
                if notes_column is not None
                else None
            )

            records.append({
                "turbine_id": turbine_id,
                **metadata,
                "value": turbine[column],
                "notes": notes,
                "source_column": column
            })

    # Define output column order.
    output_columns = [
        "turbine_id",
        "section_code",
        "section_abbreviation",
        "section_name",
        "subgroup",
        "item",
        "record_type",
        "value",
        "notes",
        "source_column"
    ]

    checklist = pd.DataFrame(
        records,
        columns=output_columns
    )

    return checklist


# Run checklist transformation pipeline.
def main():

    df = load_data()

    checklist = create_checklist_dataset(df)

    print("\nChecklist Dataset")
    print(f"Rows: {checklist.shape[0]}")
    print(f"Columns: {checklist.shape[1]}")

    print("\nRecord Type Distribution:")
    print(checklist["record_type"].value_counts())

    print("\nSection Distribution:")
    print(checklist["section_code"].value_counts())

    # Create output directory.
    PROCESSED_DATA.mkdir(parents=True, exist_ok=True)

    # Save checklist dataset.
    output_file = PROCESSED_DATA / "Checklist.csv"

    checklist.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nChecklist dataset saved to: {output_file}")


if __name__ == "__main__":
    main()