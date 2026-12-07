import pandas as pd

from src.data_utils import PROJECT_ROOT, PROCESSED_DATA


# Configuration.

INPUT_FILE = PROCESSED_DATA / "Checklist_review.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
IMPACTFUL_FILE = OUTPUT_DIR / "impactful_missing_values.csv"

EXPECTED_RECORD_TYPES = {
    "checklist_item",
    "other_nonconformity",
    "general_comment",
}


# Helpers.

def is_empty(series):
    """
    Identifies missing values, empty strings and whitespace-only strings.
    Does not modify the original data.
    """
    return (
        series.isna()
        | series.astype("string").str.strip().eq("").fillna(False)
    )


def classify_empty_records(df):
    """
    Identifies impactful records with empty values and their respective
    classification flags.
    """

    empty_value = is_empty(df["value"])
    empty_notes = is_empty(df["notes"])

    empty_records = df.loc[empty_value].copy()

    empty_records["checklist_item_missing_value"] = (
        empty_records["record_type"] == "checklist_item"
    )

    empty_records["notes_without_value"] = (
        ~empty_notes.loc[empty_value]
    )

    empty_records["is_impactful"] = (
        empty_records["checklist_item_missing_value"]
        | empty_records["notes_without_value"]
    )

    return empty_records


# Reporting.

def print_section(title, data):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)
    print(data)


# Main.

def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Review file not found: {INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

    required_columns = {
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
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {sorted(missing_columns)}"
        )

    # Validate record types.

    unexpected_types = (
        set(df["record_type"].dropna().unique())
        - EXPECTED_RECORD_TYPES
    )

    if unexpected_types:
        raise ValueError(
            f"Unexpected record types: {sorted(unexpected_types)}"
        )

    if df["record_type"].isna().any():
        raise ValueError("Some records have an empty record_type.")

    # Identify empty values.

    empty_value_mask = is_empty(df["value"])
    empty_notes_mask = is_empty(df["notes"])

    empty_count = int(empty_value_mask.sum())

    # Classify impactful records.

    triage = classify_empty_records(df)

    impactful = triage.loc[
        triage["is_impactful"]
    ].copy()

    checklist_missing_count = int(
        triage["checklist_item_missing_value"].sum()
    )

    notes_without_value_count = int(
        triage["notes_without_value"].sum()
    )

    optional_empty_count = int(
        (
            empty_value_mask
            & empty_notes_mask
            & df["record_type"].isin({
                "other_nonconformity",
                "general_comment",
            })
        ).sum()
    )

    # Check classification completeness.

    classified_empty_count = (
        checklist_missing_count
        + optional_empty_count
    )

    if classified_empty_count != empty_count:
        raise ValueError(
            "Classification incomplete: "
            f"{classified_empty_count} classified out of "
            f"{empty_count} records with empty values."
        )

    if impactful["is_impactful"].ne(True).any():
        raise ValueError(
            "The output contains records without an impactful condition."
        )

    if len(impactful) != int(
        (
            triage["checklist_item_missing_value"]
            | triage["notes_without_value"]
        ).sum()
    ):
        raise ValueError("Impactful records were not fully identified.")

    # Additional diagnostics.

    print_section(
        "IMPACTFUL MISSING VALUES BY TURBINE",
        impactful["turbine_id"]
        .value_counts()
        .sort_index()
        .to_string(),
    )

    print_section(
        "MISSING VALUES BY TURBINE AND SECTION",
        pd.crosstab(
            impactful["turbine_id"],
            impactful["section_abbreviation"],
        ).to_string(),
    )

    print_section(
        "RECORDS WITH NOTES BUT NO VALUE",
        impactful.loc[
            impactful["notes_without_value"],
            [
                "turbine_id",
                "section_abbreviation",
                "subgroup",
                "item",
                "record_type",
                "value",
                "notes",
                "source_column",
            ],
        ].to_string(index=False),
    )

    print_section(
        "PARTIALLY MISSING ITEMS",
        impactful.groupby(
            ["section_abbreviation", "subgroup", "item"],
            dropna=False,
        )
        .size()
        .loc[
            lambda counts: counts < df["turbine_id"].nunique()
        ]
        .to_string(),
    )

    # Export results.

    impactful.to_csv(
        IMPACTFUL_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    # Summary.

    print_section(
        "EMPTY VALUE TRIAGE - SUMMARY",
        f"""
Total records:                  {len(df)}
Records with empty value:       {empty_count}
Impactful missing records:      {len(impactful)}
Acceptable empty records:       {optional_empty_count}

Checklist items without value: {checklist_missing_count}
Records with notes but no value: {notes_without_value_count}
""",
    )

    print_section(
        "IMPACTFUL CONDITIONS",
        f"""
Checklist item missing value: {checklist_missing_count}
Notes without value:          {notes_without_value_count}
""",
    )

    print_section(
        "IMPACTFUL MISSING VALUES BY SECTION",
        impactful["section_abbreviation"]
        .value_counts(dropna=False)
        .to_string(),
    )

    print_section(
        "IMPACTFUL MISSING VALUES BY ITEM",
        impactful.groupby(
            ["section_abbreviation", "subgroup", "item"],
            dropna=False,
        )
        .size()
        .sort_values(ascending=False)
        .to_string(),
    )

    print_section(
        "OUTPUT FILE",
        str(IMPACTFUL_FILE),
    )

    print("Triage completed successfully.")


if __name__ == "__main__":
    main()
