import pandas as pd

from src.inspect_checklist import load_checklist


# Define the default columns for frequency analysis.
DEFAULT_COLUMNS = [
    "turbine_id",
    "section_code",
    "section_abbreviation",
    "section_name",
    "subgroup",
    "item",
    "record_type",
    "value"
]


# Print the frequency of distinct values in selected columns.
def print_value_counts(df, columns=None):
    """
    Print distinct values and their frequencies for each column.

    Missing and whitespace-only values are kept distinguishable.
    """

    if columns is None:
        columns = DEFAULT_COLUMNS

    missing_columns = [
        column for column in columns
        if column not in df.columns
    ]

    if missing_columns:
        raise KeyError(
            f"Columns not found: {missing_columns}"
        )

    for column in columns:

        print(f"\n{'=' * 60}")
        print(f"Column: {column}")
        print(f"{'=' * 60}")

        counts = df[column].value_counts(dropna=False)

        for value, count in counts.items():

            if pd.isna(value):
                label = "<NaN>"

            elif isinstance(value, str):

                if value == "":
                    label = "<empty string>"

                elif value.isspace():
                    label = f"<whitespace: {repr(value)}>"

                else:
                    label = repr(value)

            else:
                label = str(value)

            print(f"{label}: {count}")

        print(f"\nTotal records: {len(df)}")
        print(f"Distinct values: {len(counts)}")


if __name__ == "__main__":

    # Load the original checklist.
    df = load_checklist(source="review")

    # Display the frequency of values in selected columns.
    print_value_counts(df)