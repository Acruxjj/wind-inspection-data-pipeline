from pathlib import Path

import pandas as pd

from src.inspect_checklist import load_checklist


# Configuration.

OUTPUT_DIR = Path("outputs")

CLASSIFICATIONS = {
    "Defeito Grave": "severe_defects.csv",
    "Ação Imediata!": "immediate_actions.csv",
}

SORT_COLUMNS = [
    "section_code",
    "item",
    "turbine_id",
]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_checklist(source="review")

    # Keep classified inspection records only.
    df = df[
        df["record_type"].isin(
            ["checklist_item", "other_nonconformity"]
        )
    ].copy()

    for classification, filename in CLASSIFICATIONS.items():

        records = df[
            df["value"].astype("string").str.strip()
            == classification
        ].copy()

        records = records.sort_values(
            SORT_COLUMNS,
            kind="stable",
        )

        output_path = OUTPUT_DIR / filename

        records.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig",
        )

        missing_notes = (
            records["notes"].isna()
            | records["notes"].astype("string").str.strip().eq("")
        )

        print(f"\n{classification}")
        print(f"Records: {len(records)}")
        print(f"Distinct items: {records['item'].nunique()}")
        print(f"Records without notes: {missing_notes.sum()}")
        print(f"Output: {output_path}")

        print("\nRecords per item:")
        print(
            records.groupby(
                ["section_code", "item"],
                dropna=False,
            )
            .agg(
                records=("turbine_id", "size"),
                turbines=("turbine_id", "nunique"),
            )
            .to_string()
        )


if __name__ == "__main__":
    main()