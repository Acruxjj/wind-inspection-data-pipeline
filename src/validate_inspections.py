import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section,
)


# Configuration.

ID_COLUMN = "Página de Título_ID/Nº Turbina"

METADATA_COLUMNS = [
    "Página de Título_ID/Nº Turbina",
    "Página de Título_Realizado em",
    "Página de Título_Realizado em_notes",
    "start",
    "lastUpdate",
    "completed",
    "score",
    "totalScore",
]

OUTPUT_FILE = PROCESSED_DATA / "Inspections.csv"


def create_expected_dataset(df):
    """Recreate the expected dataset from the original source."""

    selected_columns = [
        column for column in df.columns
        if column in METADATA_COLUMNS
        or identify_section(column) in ["A", "B"]
    ]

    expected = df[selected_columns].copy()

    expected = expected.sort_values(
        by=ID_COLUMN,
        key=lambda column: pd.to_numeric(column, errors="raise"),
        ignore_index=True,
    )

    return expected


def validate_structure(original, expected, actual):
    errors = []

    print("\n1. STRUCTURE")

    if not OUTPUT_FILE.exists():
        errors.append("Inspections.csv not found.")
        print("Output file: ERROR")
        return errors

    print("Output file: OK")

    if actual.columns.tolist() == expected.columns.tolist():
        print("Column names and order: OK")
    else:
        errors.append("Output columns differ from expected columns.")
        print("Column names and order: ERROR")

    if actual.shape[0] == expected.shape[0]:
        print(f"Expected record count ({len(expected)}): OK")
    else:
        errors.append("Unexpected number of records.")
        print(f"Expected record count ({len(expected)}): ERROR")

    if actual.shape == expected.shape:
        print(f"Expected dimensions ({expected.shape}): OK")
    else:
        errors.append("Output dimensions differ from expected dimensions.")
        print(f"Expected dimensions ({expected.shape}): ERROR")

    missing_metadata = [
        column for column in METADATA_COLUMNS
        if column not in original.columns
    ]

    if not missing_metadata:
        print("Required metadata columns in original: OK")
    else:
        errors.append(
            f"Missing metadata columns in original: {missing_metadata}"
        )
        print("Required metadata columns in original: ERROR")

    return errors


def validate_integrity(expected, actual):
    errors = []

    print("\n2. INTEGRITY AND TRACEABILITY")

    if ID_COLUMN not in actual.columns:
        errors.append(f"Missing ID column: {ID_COLUMN}")
        print("Turbine IDs: ERROR")
        return errors

    expected_ids = expected[ID_COLUMN]
    actual_ids = actual[ID_COLUMN]

    if actual_ids.notna().all():
        print("No missing turbine IDs: OK")
    else:
        errors.append("Missing turbine IDs.")
        print("No missing turbine IDs: ERROR")

    if not actual_ids.duplicated().any():
        print("No duplicate turbine IDs: OK")
    else:
        errors.append("Duplicate turbine IDs.")
        print("No duplicate turbine IDs: ERROR")

    if actual_ids.tolist() == expected_ids.tolist():
        print("Turbine IDs and ordering preserved: OK")
    else:
        errors.append("Turbine IDs or ordering differ from expected.")
        print("Turbine IDs and ordering preserved: ERROR")

    if actual.columns.tolist() == expected.columns.tolist():
        print("All expected source fields are represented: OK")
    else:
        missing = set(expected.columns) - set(actual.columns)
        unexpected = set(actual.columns) - set(expected.columns)

        if missing:
            errors.append(f"Missing source fields: {sorted(missing)}")

        if unexpected:
            errors.append(f"Unexpected fields: {sorted(unexpected)}")

        print("All expected source fields are represented: ERROR")

    return errors


def validate_values(expected, actual):
    errors = []

    print("\n3. VALUE PRESERVATION")

    if expected.shape != actual.shape:
        errors.append(
            "Value comparison skipped: dataset dimensions differ."
        )
        print("Source values preserved: ERROR")
        return errors

    if expected.columns.tolist() != actual.columns.tolist():
        errors.append(
            "Value comparison skipped: column structures differ."
        )
        print("Source values preserved: ERROR")
        return errors

    try:
        pd.testing.assert_frame_equal(
            expected.reset_index(drop=True),
            actual.reset_index(drop=True),
            check_dtype=False,
            check_exact=False,
        )

        print("All values match the expected transformation: OK")

    except AssertionError as error:
        errors.append("Differences found between expected and actual values.")

        print("All values match the expected transformation: ERROR")
        print("\nComparison details:")
        print(str(error).split("\n")[0:8])

    return errors


def main():

    print("=" * 60)
    print("INSPECTIONS VALIDATION")
    print("=" * 60)

    original = load_data()

    expected = create_expected_dataset(original)

    if not OUTPUT_FILE.exists():
        print("\nERROR: Inspections.csv not found.")
        return

    actual = pd.read_csv(
        OUTPUT_FILE,
        encoding="utf-8-sig",
    )

    errors = []

    errors.extend(
        validate_structure(original, expected, actual)
    )

    errors.extend(
        validate_integrity(expected, actual)
    )

    errors.extend(
        validate_values(expected, actual)
    )

    print("\n" + "=" * 60)
    print("FINAL RESULT")
    print("=" * 60)

    print(f"Validation errors: {len(errors)}")

    if errors:
        print("\nIssues found:")

        for error in errors:
            print(f"- {error}")

        print("\nInspections validation failed.")

    else:
        print("Inspections dataset validated successfully.")


if __name__ == "__main__":
    main()