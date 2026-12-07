import html
import webbrowser

import pandas as pd

from src.data_utils import PROJECT_ROOT, PROCESSED_DATA


# Define input and output paths.
CHECKLIST_FILES = {
    "original": PROCESSED_DATA / "Checklist.csv",
    "review": PROCESSED_DATA / "Checklist_review.csv"
}

OUTPUT_DIR = PROJECT_ROOT / "outputs"
HTML_FILE = OUTPUT_DIR / "checklist_view.html"


# Define the default columns shown in the visualization.
DEFAULT_COLUMNS = [
    "turbine_id",
    "section_code",
    "section_abbreviation",
    "subgroup",
    "item",
    "record_type",
    "value",
    "notes"
]


# Load the original or working checklist dataset.
def load_checklist(source="review"):
    """
    Load the original or working checklist dataset.

    source must be either 'original' or 'review'.
    """

    if source not in CHECKLIST_FILES:
        raise ValueError(
            "Invalid source. Use 'original' or 'review'."
        )

    file_path = CHECKLIST_FILES[source]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Checklist file not found: {file_path}"
        )

    return pd.read_csv(
        file_path,
        encoding="utf-8-sig"
    )


# Apply a case-insensitive literal text filter.
def filter_text(df, column, query):
    """Filter rows containing a literal, case-insensitive text query."""

    if query is None:
        return df

    return df[
        df[column]
        .fillna("")
        .astype(str)
        .str.contains(
            str(query),
            case=False,
            regex=False
        )
    ]


# Filter checklist records.
def filter_checklist(
    df,
    turbine_ids=None,
    section_code=None,
    section_abbreviation=None,
    section_name=None,
    subgroup=None,
    item=None,
    record_type=None,
    value_contains=None,
    notes_contains=None,
    value_is_empty=None
):
    """
    Filter checklist records using optional, combinable criteria.

    Text filters use partial, case-insensitive matching.
    Section codes, abbreviations, and record types use exact matching.
    """

    filtered = df

    # Filter by turbine IDs.
    if turbine_ids is not None:

        if isinstance(turbine_ids, (int, str)):
            turbine_ids = [turbine_ids]

        turbine_ids = pd.to_numeric(
            pd.Series(turbine_ids),
            errors="coerce"
        ).dropna()

        filtered = filtered[
            filtered["turbine_id"].isin(turbine_ids)
        ]

    # Filter by exact section code.
    if section_code is not None:

        filtered = filtered[
            filtered["section_code"]
            .fillna("")
            .astype(str)
            .str.upper()
            == str(section_code).strip().upper()
        ]

    # Filter by exact section abbreviation.
    if section_abbreviation is not None:

        filtered = filtered[
            filtered["section_abbreviation"]
            .fillna("")
            .astype(str)
            .str.upper()
            == str(section_abbreviation).strip().upper()
        ]

    # Filter by section name, subgroup, and item.
    for column, query in [
        ("section_name", section_name),
        ("subgroup", subgroup),
        ("item", item)
    ]:
        filtered = filter_text(filtered, column, query)

    # Filter by exact record type.
    if record_type is not None:

        filtered = filtered[
            filtered["record_type"]
            .fillna("")
            .astype(str)
            == str(record_type)
        ]

    # Search within values and notes.
    filtered = filter_text(
        filtered,
        "value",
        value_contains
    )

    filtered = filter_text(
        filtered,
        "notes",
        notes_contains
    )

    # Filter empty or non-empty values.
    if value_is_empty is not None:

        empty_values = (
            filtered["value"].isna()
            | filtered["value"].astype(str).str.strip().eq("")
        )

        filtered = filtered[
            empty_values if value_is_empty else ~empty_values
        ]

    return filtered.reset_index(drop=True)


# Escape text and prepare line breaks for HTML display.
def format_display_text(value, preserve_line_breaks=False):
    """
    Escape HTML characters and optionally convert line breaks to <br>.

    Does not modify the source DataFrame.
    """

    if pd.isna(value):
        return value

    text = html.escape(str(value))

    if preserve_line_breaks:
        text = (
            text
            .replace("\r\n", "\n")
            .replace("\r", "\n")
            .replace("\n", "<br>")
        )

    return text


# Export a DataFrame as a readable HTML table.
def show_checklist(
    df,
    columns=None,
    open_browser=True
):
    """
    Render selected DataFrame columns as an HTML table.

    The HTML file is overwritten on each call.
    The returned DataFrame retains its original values.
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

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Create a display copy to preserve the original data.
    view = df[columns].copy()

    # Escape all text columns before generating HTML.
    for column in view.select_dtypes(
        include=["object", "string"]
    ).columns:

        preserve_line_breaks = column in {"value", "notes"}

        view[column] = view[column].map(
            lambda value: format_display_text(
                value,
                preserve_line_breaks=preserve_line_breaks
            )
        )

    table_html = view.to_html(
        index=False,
        border=0,
        na_rep="—",
        escape=False,
        classes="checklist-table"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Checklist Inspection Viewer</title>

    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 24px;
            color: #222;
            background: #f5f5f5;
        }}

        h1 {{
            font-size: 22px;
            margin-bottom: 8px;
        }}

        .summary {{
            margin-bottom: 18px;
            color: #555;
        }}

        .table-container {{
            overflow-x: auto;
            max-height: 80vh;
            overflow-y: auto;
            background: white;
            border: 1px solid #ddd;
            border-radius: 6px;
        }}

        table {{
            border-collapse: collapse;
            width: 100%;
            min-width: 1100px;
        }}

        th, td {{
            border: 1px solid #ddd;
            padding: 10px;
            text-align: left;
            vertical-align: top;
            white-space: normal;
            overflow-wrap: anywhere;
            min-width: 120px;
            max-width: 420px;
            line-height: 1.5;
        }}

        th {{
            position: sticky;
            top: 0;
            background: #333;
            color: white;
            z-index: 1;
        }}

        tr:nth-child(even) {{
            background: #f2f2f2;
        }}

        tr:hover {{
            background: #e8eef5;
        }}

        td:first-child, th:first-child {{
            min-width: 75px;
        }}
    </style>
</head>

<body>
    <h1>Checklist Inspection Viewer</h1>

    <div class="summary">
        Records displayed: {len(view)}
    </div>

    <div class="table-container">
        {table_html}
    </div>
</body>
</html>
"""

    HTML_FILE.write_text(
        html_content,
        encoding="utf-8"
    )

    print(f"Records displayed: {len(view)}")
    print(f"HTML file saved to: {HTML_FILE}")

    if open_browser:
        webbrowser.open(HTML_FILE.resolve().as_uri())

    return df[columns].copy()


# Filter and display checklist records in one step.
def inspect_checklist(
    source="review",
    turbine_ids=None,
    section_code=None,
    section_abbreviation=None,
    section_name=None,
    subgroup=None,
    item=None,
    record_type=None,
    value_contains=None,
    notes_contains=None,
    value_is_empty=None,
    columns=None,
    open_browser=True
):
    """
    Load, filter, and display checklist records.

    All filter arguments are optional and can be combined.
    """

    df = load_checklist(source=source)

    filtered = filter_checklist(
        df=df,
        turbine_ids=turbine_ids,
        section_code=section_code,
        section_abbreviation=section_abbreviation,
        section_name=section_name,
        subgroup=subgroup,
        item=item,
        record_type=record_type,
        value_contains=value_contains,
        notes_contains=notes_contains,
        value_is_empty=value_is_empty
    )

    return show_checklist(
        filtered,
        columns=columns,
        open_browser=open_browser
    )


# Compare the same item across turbines.
def show_item_comparison(
    item_query,
    source="review",
    section_code=None,
    subgroup=None,
    columns=None,
    open_browser=True
):
    """
    Display matching item records across all turbines.

    Item matching is partial and case-insensitive.
    """

    return inspect_checklist(
        source=source,
        section_code=section_code,
        subgroup=subgroup,
        item=item_query,
        columns=columns,
        open_browser=open_browser
    )


if __name__ == "__main__":

    # Display the complete checklist.
    inspect_checklist()

    # Filter by turbine.
    # inspect_checklist(turbine_ids=1)

    # Filter by section.
    # inspect_checklist(section_code="H")

    # Compare selected turbines.
    # inspect_checklist(turbine_ids=[1, 2, 3], section_code="H")

    # Search for an item or subgroup.
    # inspect_checklist(item="Porta de Acesso")
    # inspect_checklist(subgroup="Carenagem")

    # Search within values or notes.
    # inspect_checklist(value_contains="Defeito")
    # inspect_checklist(notes_contains="oxidação")

    # Find empty or non-empty values.
    # inspect_checklist(value_is_empty=True)
    # inspect_checklist(value_is_empty=False)

    # Filter by record type.
    # inspect_checklist(record_type="checklist_item")
    # inspect_checklist(record_type="other_nonconformity")
    # inspect_checklist(record_type="general_comment")

    # Use the reviewed dataset.
    # inspect_checklist(source="review")

    # Compare the same item across turbines.
    # show_item_comparison("Porta de Acesso", section_code="M")