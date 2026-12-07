import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section,
)


ID_COLUMN = "Página de Título_ID/Nº Turbina"

CHECKLIST_SECTIONS = set("CDEFGHIJKLMNOPQ")

EXPECTED_COLUMNS = [
    "turbine_id",
    "section_code",
    "section_abbreviation",
    "section_name",
    "subgroup",
    "item",
    "record_type",
    "value",
    "notes",
    "source_column",
]

EXPECTED_RECORD_TYPES = {
    "checklist_item",
    "other_nonconformity",
    "general_comment",
}

EXPECTED_RESULTS = {
    "Verificado",
    "Defeito Ligeiro",
    "Defeito Grave",
    "Ação Imediata!",
}


# Helpers.

def normalize_text(value):

    if pd.isna(value):
        return value

    return str(value).replace("\r\n", "\n").replace("\r", "\n")


def is_empty(series):

    return (
        series.isna()
        | series.astype("string").str.strip().eq("").fillna(False)
    )


def check(condition, description, errors):

    status = "OK" if condition else "FAILED"
    print(f"{description}: {status}")

    if not condition:
        errors.append(description)


# Validation.

def main():

    errors = []

    original_path = PROCESSED_DATA / "Checklist.csv"
    review_path = PROCESSED_DATA / "Checklist_review.csv"

    if not original_path.exists() or not review_path.exists():
        raise FileNotFoundError("Checklist or review file not found.")

    original = load_data()
    baseline = pd.read_csv(original_path, encoding="utf-8-sig")
    review = pd.read_csv(review_path, encoding="utf-8-sig")

    print("\n" + "=" * 60)
    print("CHECKLIST REVIEW VALIDATION")
    print("=" * 60)

    # 1. Structure.

    print("\n1. STRUCTURE")

    check(
        baseline.columns.tolist() == EXPECTED_COLUMNS,
        "Baseline columns",
        errors,
    )

    check(
        review.columns.tolist() == EXPECTED_COLUMNS,
        "Review columns",
        errors,
    )

    expected_fields = {
        normalize_text(column)
        for column in original.columns
        if identify_section(column) in CHECKLIST_SECTIONS
        and not column.endswith("_notes")
    }

    expected_records = len(original) * len(expected_fields)

    check(
        len(review) == expected_records,
        f"Expected record count ({expected_records})",
        errors,
    )

    check(
        len(review) == len(baseline),
        "Record count preserved from baseline",
        errors,
    )

    # 2. Integrity and traceability.

    print("\n2. INTEGRITY AND TRACEABILITY")

    original_ids = set(
        pd.to_numeric(original[ID_COLUMN], errors="raise")
    )

    review_ids = set(
        pd.to_numeric(review["turbine_id"], errors="raise")
    )

    check(
        original_ids == review_ids,
        "Turbine IDs match original dataset",
        errors,
    )

    check(
        review["turbine_id"].isna().sum() == 0,
        "No missing turbine IDs",
        errors,
    )

    check(
        review["source_column"].isna().sum() == 0,
        "No missing source references",
        errors,
    )

    review_fields = review["source_column"].map(normalize_text)

    actual_fields = set(review_fields)

    check(
        actual_fields == expected_fields,
        "All original source fields are represented",
        errors,
    )

    original_columns = {
        normalize_text(column)
        for column in original.columns
    }

    check(
        actual_fields.issubset(original_columns),
        "All source references exist in original dataset",
        errors,
    )

    expected_pairs = {
        (turbine_id, field)
        for turbine_id in original_ids
        for field in expected_fields
    }

    actual_pairs = set(
        zip(review["turbine_id"], review_fields)
    )

    check(
        actual_pairs == expected_pairs,
        "All turbine/source combinations are preserved",
        errors,
    )

    check(
        not review.duplicated(
            subset=["turbine_id", "source_column"]
        ).any(),
        "No duplicate turbine/source records",
        errors,
    )

    # 3. Classification.

    print("\n3. CLASSIFICATION")

    check(
        set(review["section_code"].dropna()) == CHECKLIST_SECTIONS,
        "All expected sections are present",
        errors,
    )

    check(
        set(review["record_type"].dropna()) == EXPECTED_RECORD_TYPES,
        "Expected record types are preserved",
        errors,
    )

    for column in [
        "section_code",
        "section_abbreviation",
        "section_name",
        "item",
        "record_type",
    ]:

        check(
            not is_empty(review[column]).any(),
            f"No missing values in {column}",
            errors,
        )

    # 4. Checklist results.

    print("\n4. CHECKLIST RESULTS")

    checklist = review.loc[
        review["record_type"] == "checklist_item"
    ]

    observed_results = set(
        checklist.loc[
            ~is_empty(checklist["value"]),
            "value",
        ].astype("string").str.strip()
    )

    check(
        observed_results.issubset(EXPECTED_RESULTS),
        "No unexpected checklist result categories",
        errors,
    )

    print("\nResult distribution:")
    print(checklist["value"].value_counts(dropna=False))

    # Final result.

    print("\n" + "=" * 60)
    print("FINAL RESULT")
    print("=" * 60)

    print("Validation errors:", len(errors))

    if errors:

        for error in errors:
            print("-", error)

        raise ValueError("Checklist review validation failed.")

    print("Checklist review validated successfully.")


if __name__ == "__main__":
    main()