import pandas as pd

from src.data_utils import (
    load_data,
    PROCESSED_DATA,
    identify_section
)


# Create column inventory.
def create_column_inventory(df):

    inventory = pd.DataFrame({
        "column_name": df.columns,
        "data_type": df.dtypes.astype(str).values,
        "non_null": df.notna().sum().values,
        "null": df.isna().sum().values,
        "unique_values": df.nunique().values
    })

    inventory["is_notes"] = inventory["column_name"].str.endswith(
        "_notes"
    )

    inventory["is_empty"] = inventory["non_null"] == 0

    inventory["section"] = inventory["column_name"].apply(
        identify_section
    )

    inventory["field_type"] = "metadata"

    inventory.loc[
        inventory["section"].notna(),
        "field_type"
    ] = "inspection"

    inventory.loc[
        inventory["is_notes"],
        "field_type"
    ] = "notes"

    return inventory


# Run inventory pipeline.
def main():

    df = load_data()

    print("\nDataset Overview: ")
    print(f"Rows: {df.shape[0]}")
    print(f"Columns: {df.shape[1]}")

    print("\nData Types: ")
    print(df.dtypes.value_counts())

    print("\nColumn Inventory: ")
    inventory = create_column_inventory(df)
    print(inventory.to_string(index=False))

    print("\nField Type Distribution: ")
    print(inventory["field_type"].value_counts())

    print("\nEmpty Columns: ")
    print(inventory["is_empty"].value_counts())

    print("\nSection Distribution: ")
    print(
        inventory["section"].value_counts(dropna=False)
    )

    # Create output directory.
    PROCESSED_DATA.mkdir(parents=True, exist_ok=True)

    # Save column inventory.
    output_file = PROCESSED_DATA / "column_inventory.csv"

    inventory.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nInventory saved to: {output_file}")


if __name__ == "__main__":
    main()