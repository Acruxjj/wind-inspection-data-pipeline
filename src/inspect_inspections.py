import html
import webbrowser

import pandas as pd

from src.data_utils import PROJECT_ROOT, PROCESSED_DATA, identify_section


# Configuration.

INPUT_FILE = PROCESSED_DATA / "Inspections.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
HTML_FILE = OUTPUT_DIR / "inspections_view.html"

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

DEFAULT_COLUMNS = [
    ID_COLUMN,
    "Página de Título_Realizado em",
]


# Load inspections dataset.
def load_inspections():
    """Load the inspections dataset."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Inspections file not found: {INPUT_FILE}"
        )

    return pd.read_csv(
        INPUT_FILE,
        encoding="utf-8-sig"
    )


# Identify the group of a column.
def identify_group(column):
    """
    Classify columns as metadata, section A, section B, or other.
    """

    if column in METADATA_COLUMNS:
        return "metadata"

    section = identify_section(column)

    if section == "A":
        return "A"

    if section == "B":
        return "B"

    return "other"


# Apply a case-insensitive literal text filter.
def filter_text(df, column, query):
    """Filter rows containing a literal, case-insensitive query."""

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


# Filter inspections.
def filter_inspections(
    df,
    turbine_ids=None,
    group=None,
    column_contains=None,
    value_contains=None,
    notes_contains=None,
    value_is_empty=None,
):
    """
    Filter inspections using optional, combinable criteria.

    group accepts: metadata, A, or B.
    Text filters use partial, case-insensitive matching.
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

        ids = pd.to_numeric(
            filtered[ID_COLUMN],
            errors="coerce"
        )

        filtered = filtered[ids.isin(turbine_ids)]

    # Filter by column group.
    if group is not None:

        valid_groups = {"metadata", "A", "B"}

        if group not in valid_groups:
            raise ValueError(
                f"Invalid group. Use one of: {valid_groups}"
            )

        selected_columns = [
            column for column in filtered.columns
            if identify_group(column) == group
        ]

        filtered = filtered[
            [column for column in selected_columns
             if column in filtered.columns]
        ]

    # Filter by column name.
    if column_contains is not None:

        selected_columns = [
            column for column in filtered.columns
            if str(column_contains).casefold() in column.casefold()
        ]

        if ID_COLUMN in filtered.columns and ID_COLUMN not in selected_columns:
            selected_columns.insert(0, ID_COLUMN)

        filtered = filtered[selected_columns]

    # Search within cell values.
    if value_contains is not None:

        mask = filtered.astype("string").apply(
            lambda column: column.str.contains(
                str(value_contains),
                case=False,
                regex=False,
                na=False
            )
        ).any(axis=1)

        filtered = filtered[mask]

    # Search within notes columns.
    if notes_contains is not None:

        notes_columns = [
            column for column in filtered.columns
            if column.endswith("_notes")
        ]

        if notes_columns:

            mask = filtered[notes_columns].astype("string").apply(
                lambda column: column.str.contains(
                    str(notes_contains),
                    case=False,
                    regex=False,
                    na=False
                )
            ).any(axis=1)

            filtered = filtered[mask]

        else:
            filtered = filtered.iloc[0:0]

    # Filter empty or non-empty values.
    if value_is_empty is not None:

        value_columns = [
            column for column in filtered.columns
            if not column.endswith("_notes")
            and column != ID_COLUMN
        ]

        if value_columns:

            empty_mask = (
                filtered[value_columns].isna()
                | filtered[value_columns].astype(str).apply(
                    lambda column: column.str.strip().eq("")
                )
            )

            mask = empty_mask.any(axis=1)

            filtered = filtered[
                mask if value_is_empty else ~mask
            ]

    return filtered.reset_index(drop=True)


# Escape text and prepare line breaks for HTML display.
def format_display_text(value):
    """Escape HTML and preserve line breaks."""

    if pd.isna(value):
        return value

    text = html.escape(str(value))

    return (
        text
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "<br>")
    )


# Export a DataFrame as an HTML table.
def show_inspections(
    df,
    columns=None,
    open_browser=True
):
    """Render selected columns as an HTML table."""

    if columns is None:
        columns = df.columns.tolist()

    missing_columns = [
        column for column in columns
        if column not in df.columns
    ]

    if missing_columns:
        raise KeyError(
            f"Columns not found: {missing_columns}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    view = df[columns].copy()

    for column in view.select_dtypes(
        include=["object", "string"]
    ).columns:

        view[column] = view[column].map(
            format_display_text
        )

    table_html = view.to_html(
        index=False,
        border=0,
        na_rep="—",
        escape=False,
        classes="inspections-table"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Inspections Viewer</title>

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
            min-width: 140px;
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
    </style>
</head>

<body>
    <h1>Inspections Viewer</h1>

    <div class="summary">
        Records displayed: {len(view)} |
        Columns displayed: {len(view.columns)}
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
    print(f"Columns displayed: {len(view.columns)}")
    print(f"HTML file saved to: {HTML_FILE}")

    if open_browser:
        webbrowser.open(HTML_FILE.resolve().as_uri())

    return df[columns].copy()


# Load, filter, and display inspections.
def inspect_inspections(
    turbine_ids=None,
    group=None,
    column_contains=None,
    value_contains=None,
    notes_contains=None,
    value_is_empty=None,
    columns=None,
    open_browser=True,
):
    """Load, filter, and display inspection records."""

    df = load_inspections()

    filtered = filter_inspections(
        df=df,
        turbine_ids=turbine_ids,
        group=group,
        column_contains=column_contains,
        value_contains=value_contains,
        notes_contains=notes_contains,
        value_is_empty=value_is_empty,
    )

    return show_inspections(
        filtered,
        columns=columns,
        open_browser=open_browser
    )


if __name__ == "__main__":

    # Display all inspection fields.
    inspect_inspections()

    # Display metadata only.
    # inspect_inspections(group="metadata")

    # Display section A.
    # inspect_inspections(group="A")

    # Display section B.
    # inspect_inspections(group="B")

    # Display one turbine.
    # inspect_inspections(turbine_ids=1)

    # Display selected turbines.
    # inspect_inspections(turbine_ids=[1, 2, 3])

    # Search column names.
    # inspect_inspections(column_contains="Potência")

    # Search within values.
    # inspect_inspections(value_contains="WIND")

    # Search within notes.
    # inspect_inspections(notes_contains="observação")

    # Find records with at least one empty field.
    # inspect_inspections(value_is_empty=True)

    # Display selected columns.
    # inspect_inspections(
    #     columns=[
    #         ID_COLUMN,
    #         "Página de Título_Realizado em",
    #         "B - DD - Dados Turbina_DD.1 - Dados gerais_DD.1.2 - Potência Nominal [kW]",
    #     ]
    # )