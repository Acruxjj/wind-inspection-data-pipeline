import pandas as pd

from src.data_utils import PROJECT_ROOT, PROCESSED_DATA


# Configuration.

INPUT_FILE = PROCESSED_DATA / "Checklist_review.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
OUTPUT_FILE = OUTPUT_DIR / "missing_notes.csv"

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

RESULTS_REQUIRING_NOTES = {
    "Defeito Ligeiro",
    "Defeito Grave",
    "Ação Imediata!",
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


def identify_missing_notes(df):
    """
    Identifies checklist items with a non-verified result
    and no corresponding notes.
    """

    empty_value = is_empty(df["value"])
    empty_notes = is_empty(df["notes"])

    normalized_value = df["value"].astype("string").str.strip()

    # Consider only checklist items with a populated value.
    checklist_mask = (
        df["record_type"].eq("checklist_item")
        & ~empty_value
    )

    # Validate non-empty checklist results.
    observed_results = set(
        normalized_value.loc[checklist_mask].dropna().unique()
    )

    unexpected_results = observed_results - EXPECTED_RESULTS

    if unexpected_results:
        raise ValueError(
            f"Unexpected checklist results: {sorted(unexpected_results)}"
        )

    # Identify results that require notes.
    requires_notes_mask = (
        checklist_mask
        & normalized_value.isin(RESULTS_REQUIRING_NOTES)
    )

    missing_notes_mask = requires_notes_mask & empty_notes

    missing_notes = df.loc[missing_notes_mask].copy()

    missing_notes["missing_notes_for_non_verified_result"] = True

    return missing_notes, requires_notes_mask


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
        "section_abbreviation",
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

    # Identify missing notes.

    missing_notes, requires_notes_mask = identify_missing_notes(df)

    requires_notes = df.loc[requires_notes_mask].copy()

    # Diagnostics.

    print_section(
        "CHECKLIST RESULTS REQUIRING NOTES",
        requires_notes["value"]
        .value_counts()
        .to_string(),
    )

    print_section(
        "MISSING NOTES BY TURBINE",
        missing_notes["turbine_id"]
        .value_counts()
        .sort_index()
        .to_string(),
    )

    print_section(
        "MISSING NOTES BY SECTION",
        missing_notes["section_abbreviation"]
        .value_counts()
        .to_string(),
    )

    print_section(
        "MISSING NOTES BY RESULT",
        missing_notes["value"]
        .value_counts()
        .to_string(),
    )

    print_section(
        "RECORDS REQUIRING REVIEW",
        missing_notes[
            [
                "turbine_id",
                "section_abbreviation",
                "subgroup",
                "item",
                "value",
                "notes",
                "source_column",
            ]
        ].to_string(index=False),
    )

    # Export problematic records.

    missing_notes.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    # Summary.

    print_section(
        "MISSING NOTES - SUMMARY",
        f"""
Total checklist records:          {int(df["record_type"].eq("checklist_item").sum())}
Records requiring notes:          {len(requires_notes)}
Records with missing notes:       {len(missing_notes)}
Records with notes:               {len(requires_notes) - len(missing_notes)}
""",
    )

    print_section(
        "OUTPUT FILE",
        str(OUTPUT_FILE),
    )

    print("Missing notes triage completed successfully.")


if __name__ == "__main__":
    main()