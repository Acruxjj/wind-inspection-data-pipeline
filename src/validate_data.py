import re
import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section,
    build_notes_column_map
)


# Define expected dataset structure.
ID_COLUMN = "Página de Título_ID/Nº Turbina"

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

CHECKLIST_SECTIONS = list("CDEFGHIJKLMNOPQ")
INSPECTION_SECTIONS = ["A", "B"]


# Load transformed datasets.
def load_transformed_data():

    inspections_file = PROCESSED_DATA / "Inspections.csv"
    checklist_file = PROCESSED_DATA / "Checklist.csv"

    if not inspections_file.exists():
        raise FileNotFoundError(inspections_file)

    if not checklist_file.exists():
        raise FileNotFoundError(checklist_file)

    inspections = pd.read_csv(
        inspections_file,
        encoding="utf-8-sig"
    )

    checklist = pd.read_csv(
        checklist_file,
        encoding="utf-8-sig"
    )

    return inspections, checklist


# Compare values while treating missing values consistently.
def values_equal(original, transformed):

    original_missing = pd.isna(original)
    transformed_missing = pd.isna(transformed)

    if original_missing and transformed_missing:
        return True

    if original_missing or transformed_missing:
        return False

    return str(original) == str(transformed)


# Identify expected checklist source columns.
def get_checklist_source_columns(df):

    return [
        column for column in df.columns
        if identify_section(column) in CHECKLIST_SECTIONS
        and not column.endswith("_notes")
    ]


# Validate dataset dimensions and structure.
def validate_structure(df, inspections, checklist):

    print("\n" + "=" * 60)
    print("1. STRUCTURE VALIDATION")
    print("=" * 60)

    print(f"Original dataset: {df.shape}")
    print(f"Inspections dataset: {inspections.shape}")
    print(f"Checklist dataset: {checklist.shape}")

    expected_inspection_columns = [
        column for column in df.columns
        if column in METADATA_COLUMNS
        or identify_section(column) in INSPECTION_SECTIONS
    ]

    expected_checklist_columns = [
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

    inspection_columns_match = (
        inspections.columns.tolist()
        == expected_inspection_columns
    )

    checklist_columns_match = (
        checklist.columns.tolist()
        == expected_checklist_columns
    )

    print(
        "Inspections columns match:",
        inspection_columns_match
    )

    print(
        "Checklist columns match:",
        checklist_columns_match
    )

    expected_inspection_rows = len(df)

    expected_checklist_rows = (
        len(df) * len(get_checklist_source_columns(df))
    )

    print(
        "Inspections row count correct:",
        len(inspections) == expected_inspection_rows
    )

    print(
        f"Checklist row count expected: {expected_checklist_rows}"
    )

    print(
        "Checklist row count correct:",
        len(checklist) == expected_checklist_rows
    )


# Validate turbine identifiers and duplicate records.
def validate_integrity(df, inspections, checklist):

    print("\n" + "=" * 60)
    print("2. INTEGRITY VALIDATION")
    print("=" * 60)

    original_ids = set(
        pd.to_numeric(df[ID_COLUMN], errors="raise")
    )

    inspection_ids = set(
        pd.to_numeric(
            inspections[ID_COLUMN],
            errors="raise"
        )
    )

    checklist_ids = set(
        pd.to_numeric(
            checklist["turbine_id"],
            errors="raise"
        )
    )

    print("Original IDs:", sorted(original_ids))
    print("Inspections IDs:", sorted(inspection_ids))
    print("Checklist IDs:", sorted(checklist_ids))

    print(
        "Inspections IDs match:",
        original_ids == inspection_ids
    )

    print(
        "Checklist IDs match:",
        original_ids == checklist_ids
    )

    print(
        "Duplicate inspection IDs:",
        inspections[ID_COLUMN].duplicated().sum()
    )

    duplicate_checklist_records = checklist.duplicated(
        subset=["turbine_id", "source_column"]
    ).sum()

    print(
        "Duplicate checklist records:",
        duplicate_checklist_records
    )

    print("\nChecklist records per turbine:")

    records_per_turbine = (
        checklist.groupby("turbine_id").size()
    )

    print(records_per_turbine)

    print(
        "Same number of records per turbine:",
        records_per_turbine.nunique() == 1
    )


# Validate source column references.
def validate_source_columns(df, inspections, checklist):

    print("\n" + "=" * 60)
    print("3. SOURCE TRACEABILITY")
    print("=" * 60)

    original_columns = set(df.columns)

    inspection_source_columns = set(inspections.columns)

    checklist_source_columns = set(
        checklist["source_column"].unique()
    )

    missing_inspection_columns = (
        inspection_source_columns - original_columns
    )

    missing_checklist_columns = (
        checklist_source_columns - original_columns
    )

    print(
        "Inspection columns absent from source:",
        len(missing_inspection_columns)
    )

    print(
        "Checklist source columns absent from source:",
        len(missing_checklist_columns)
    )

    notes_column_map = build_notes_column_map(df.columns)

    unpaired_checklist_fields = [
        column for column in checklist_source_columns
        if column.rstrip() not in notes_column_map
    ]

    print(
        "Checklist fields without paired notes columns:",
        len(unpaired_checklist_fields)
    )


# Validate values against the original dataset.
def validate_values(df, inspections, checklist):

    print("\n" + "=" * 60)
    print("4. VALUE FIDELITY")
    print("=" * 60)

    inspection_errors = []

    for _, row in inspections.iterrows():

        turbine_id = row[ID_COLUMN]

        original_row = df[
            pd.to_numeric(df[ID_COLUMN], errors="raise")
            == pd.to_numeric(turbine_id, errors="raise")
        ]

        if len(original_row) != 1:
            inspection_errors.append(
                (turbine_id, "Original row not unique")
            )
            continue

        original_row = original_row.iloc[0]

        for column in inspections.columns:

            if column not in df.columns:
                continue

            if not values_equal(
                original_row[column],
                row[column]
            ):
                inspection_errors.append(
                    (turbine_id, column)
                )

    checklist_errors = []

    original_ids = pd.to_numeric(
        df[ID_COLUMN],
        errors="raise"
    )

    notes_column_map = build_notes_column_map(df.columns)

    for _, row in checklist.iterrows():

        turbine_id = row["turbine_id"]
        source_column = row["source_column"]

        original_row = df[
            original_ids == pd.to_numeric(
                turbine_id,
                errors="raise"
            )
        ]

        if len(original_row) != 1:
            checklist_errors.append(
                (turbine_id, source_column, "Original row not unique")
            )
            continue

        original_value = original_row.iloc[0][source_column]

        if not values_equal(original_value, row["value"]):
            checklist_errors.append(
                (turbine_id, source_column, "value mismatch")
            )

        notes_column = notes_column_map.get(source_column.rstrip())

        if notes_column is not None:

            original_notes = original_row.iloc[0][notes_column]

            if not values_equal(original_notes, row["notes"]):
                checklist_errors.append(
                    (turbine_id, source_column, "notes mismatch")
                )

        elif not pd.isna(row["notes"]):

            checklist_errors.append(
                (turbine_id, source_column, "unexpected notes")
            )

    print("Inspection value mismatches:", len(inspection_errors))
    print("Checklist value mismatches:", len(checklist_errors))

    if inspection_errors:
        print("\nInspection mismatch examples:")
        print(inspection_errors[:10])

    if checklist_errors:
        print("\nChecklist mismatch examples:")
        print(checklist_errors[:10])


# Validate checklist hierarchy.
def validate_hierarchy(checklist):

    print("\n" + "=" * 60)
    print("5. CHECKLIST HIERARCHY")
    print("=" * 60)

    expected_sections = set(CHECKLIST_SECTIONS)

    observed_sections = set(
        checklist["section_code"].dropna().unique()
    )

    print(
        "All checklist sections present:",
        expected_sections == observed_sections
    )

    print("\nRecords per section:")

    print(
        checklist.groupby("section_code").size()
    )

    print("\nRecord type distribution:")

    print(
        checklist["record_type"].value_counts(dropna=False)
    )

    print("\nMissing hierarchy fields:")

    for column in [
        "section_code",
        "section_abbreviation",
        "section_name",
        "item",
        "record_type"
    ]:

        print(
            f"{column}: {checklist[column].isna().sum()}"
        )



# Reconstruct the expected hierarchy from an original column name.
def parse_expected_hierarchy(source_column):

    column = source_column.removesuffix("_notes")

    parts = column.split("_", 2)

    section_header = parts[0]

    section_match = re.match(
        r"^([C-Q])\s*[-–]\s*([A-Z][A-Z0-9]{0,3})\s*[-–]\s*(.*)$",
        section_header
    )

    if not section_match:
        return None

    section_code = section_match.group(1)
    section_abbreviation = section_match.group(2)
    section_name = section_match.group(3).strip()

    subgroup = None
    item = None

    if len(parts) == 2:
        item = parts[1].strip()

    elif len(parts) == 3:
        subgroup = parts[1].strip()
        item = parts[2].strip()

    if item and "Comentário Geral" in item:
        record_type = "general_comment"

    elif item and "Não conformidades" in item:
        record_type = "other_nonconformity"

    elif subgroup and item:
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


# Compare parsed hierarchy against the transformed checklist.
def validate_parsed_hierarchy(checklist):

    print("\n" + "=" * 60)
    print("6. PARSED HIERARCHY VALIDATION")
    print("=" * 60)

    hierarchy_columns = [
        "section_code",
        "section_abbreviation",
        "section_name",
        "subgroup",
        "item",
        "record_type"
    ]

    errors = []

    for _, row in checklist.iterrows():

        expected = parse_expected_hierarchy(
            row["source_column"]
        )

        if expected is None:
            errors.append(
                (row["source_column"], "Invalid section header")
            )
            continue

        for column in hierarchy_columns:

            if not values_equal(
                expected[column],
                row[column]
            ):
                errors.append(
                    (
                        row["source_column"],
                        column,
                        expected[column],
                        row[column]
                    )
                )

    print("Hierarchy inconsistencies:", len(errors))

    if errors:
        print("\nExamples:")
        for error in errors[:15]:
            print(error)


# Validate record type classification.
def validate_record_types(checklist):

    print("\n" + "=" * 60)
    print("7. RECORD TYPE VALIDATION")
    print("=" * 60)

    errors = []

    for _, row in checklist.iterrows():

        expected = parse_expected_hierarchy(
            row["source_column"]
        )

        if expected is None:
            continue

        if row["record_type"] != expected["record_type"]:
            errors.append(
                (
                    row["source_column"],
                    expected["record_type"],
                    row["record_type"]
                )
            )

    print("Classification inconsistencies:", len(errors))

    if errors:
        print("\nExamples:")
        for error in errors[:15]:
            print(error)

    print("\nClassification distribution:")
    print(checklist["record_type"].value_counts(dropna=False))


# Validate notes columns and their preservation.
def validate_notes(df, inspections, checklist):

    print("\n" + "=" * 60)
    print("8. NOTES VALIDATION")
    print("=" * 60)

    original_columns = set(df.columns)

    # Identify all notes columns in the original dataset.
    source_notes_columns = {
        column for column in df.columns
        if column.endswith("_notes")
    }

    # Normalize trailing spaces only for matching.
    primary_column_names = {
        column.rstrip()
        for column in df.columns
        if not column.endswith("_notes")
    }

    # Identify notes columns without corresponding primary fields.
    orphan_notes = [
        column for column in source_notes_columns
        if column.removesuffix("_notes").rstrip()
        not in primary_column_names
    ]

    print("Original notes columns:", len(source_notes_columns))
    print("Notes columns without primary fields:", len(orphan_notes))

    if orphan_notes:
        print("\nNotes columns without primary fields:")
        for column in orphan_notes:
            print(column)

    # Match notes columns with their primary fields.
    notes_column_map = build_notes_column_map(df.columns)

    checklist_source_columns = checklist["source_column"].unique()

    paired_notes = 0
    unpaired_notes = 0
    notes_errors = []

    original_ids = pd.to_numeric(
        df[ID_COLUMN],
        errors="raise"
    )

    for source_column in checklist_source_columns:

        notes_column = notes_column_map.get(source_column.rstrip())

        if notes_column is not None:
            paired_notes += 1
        else:
            unpaired_notes += 1

        for _, row in checklist[
            checklist["source_column"] == source_column
        ].iterrows():

            original_row = df[
                original_ids == pd.to_numeric(
                    row["turbine_id"],
                    errors="raise"
                )
            ]

            if len(original_row) != 1:
                notes_errors.append(
                    (row["turbine_id"], source_column, "Original row not unique")
                )
                continue

            if notes_column is not None:

                original_notes = original_row.iloc[0][notes_column]

                if not values_equal(original_notes, row["notes"]):
                    notes_errors.append(
                        (row["turbine_id"], source_column, "Notes mismatch")
                    )

            elif not pd.isna(row["notes"]):
                notes_errors.append(
                    (row["turbine_id"], source_column, "Unexpected notes")
                )

    print("\nChecklist fields with paired notes:", paired_notes)
    print("Checklist fields without paired notes:", unpaired_notes)
    print("Notes inconsistencies:", len(notes_errors))

    if notes_errors:
        print("\nExamples:")
        for error in notes_errors[:15]:
            print(error)

    # Check whether notes-only fields were preserved in Inspections.
    preserved_orphan_notes = [
        column for column in orphan_notes
        if column in inspections.columns
    ]

    print(
        "\nNotes-only fields preserved in Inspections:",
        len(preserved_orphan_notes),
        "of",
        len(orphan_notes)
    )


# Verify that every expected C-Q source field appears in Checklist.
def validate_checklist_source_coverage(df, checklist):

    print("\n" + "=" * 60)
    print("9. CHECKLIST SOURCE COVERAGE")
    print("=" * 60)

    expected_columns = set(
        get_checklist_source_columns(df)
    )

    actual_columns = set(
        checklist["source_column"].unique()
    )

    missing_columns = expected_columns - actual_columns
    unexpected_columns = actual_columns - expected_columns

    print("Expected checklist source fields:", len(expected_columns))
    print("Fields represented in Checklist:", len(actual_columns))
    print("Missing source fields:", len(missing_columns))
    print("Unexpected source fields:", len(unexpected_columns))

    if missing_columns:
        print("\nMissing fields:")
        for column in sorted(missing_columns):
            print(column)

    if unexpected_columns:
        print("\nUnexpected fields:")
        for column in sorted(unexpected_columns):
            print(column)


# Run validation.
def main():

    df = load_data()

    inspections, checklist = load_transformed_data()

    validate_structure(df, inspections, checklist)

    validate_integrity(df, inspections, checklist)

    validate_source_columns(df, inspections, checklist)

    validate_values(df, inspections, checklist)

    validate_hierarchy(checklist)

    validate_parsed_hierarchy(checklist)

    validate_record_types(checklist)

    validate_notes(df, inspections, checklist)

    validate_checklist_source_coverage(df, checklist)

    print("\n" + "=" * 60)
    print("VALIDATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()