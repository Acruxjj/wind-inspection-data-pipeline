from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# Project paths.
ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"

OUTPUT_FILE = OUTPUT_DIR / "Inspecoes_Aerogeradores.xlsx"


# Source files and worksheet names.
FILES = {
    "Checklist": PROCESSED_DIR / "Checklist_review.csv",
    "Inspecoes": PROCESSED_DIR / "Inspections.csv",
    "Defeitos_Graves": OUTPUT_DIR / "severe_defects.csv",
    "Acoes_Imediatas": OUTPUT_DIR / "immediate_actions.csv",
    "Dados_Ausentes": OUTPUT_DIR / "impactful_missing_values.csv",
}


def load_datasets():
    datasets = {}

    for sheet_name, filepath in FILES.items():

        if not filepath.exists():
            raise FileNotFoundError(
                f"File not found: {filepath}"
            )

        df = pd.read_csv(filepath)

        # Preserve all source columns, including entirely empty ones.
        datasets[sheet_name] = df

    return datasets


def create_readme(datasets):
    checklist_columns = [
        ("turbine_id", "Identificador do aerogerador."),
        ("section_code", "Código da seção da inspeção."),
        ("section_abbreviation", "Abreviação da seção."),
        ("section_name", "Nome da seção."),
        ("subgroup", "Grupo ou subgrupo do item inspecionado."),
        ("item", "Descrição do teste ou item inspecionado."),
        ("record_type", "Tipo de registro: item de checklist ou não conformidade adicional."),
        ("value", "Classificação ou resultado registrado."),
        ("notes", "Observações dos inspetores."),
        ("source_column", "Coluna correspondente na planilha de origem."),
    ]

    rows = [
        (
            "FINALIDADE",
            "Base tratada das inspeções eletromecânicas de nove aerogeradores. "
            "Organizada para consulta, análise e rastreabilidade dos registros."
        ),

        ("ORGANIZAÇÃO DAS ABAS", ""),
        (
            "Checklist",
            "Registros individuais dos itens de inspeção e não conformidades adicionais."
        ),
        (
            "Inspecoes",
            "Dados gerais, técnicos e operacionais dos nove aerogeradores."
        ),
        (
            "Defeitos_Graves",
            "Registros classificados como defeito grave."
        ),
        (
            "Acoes_Imediatas",
            "Registros classificados como ação imediata."
        ),
        (
            "Dados_Ausentes",
            "Registros de itens de checklist sem resultado preenchido, "
            "selecionados para revisão."
        ),

        ("ORIENTAÇÕES", ""),
        (
            "Rastreabilidade",
            "A coluna source_column permite localizar o registro na planilha de origem."
        ),
        (
            "Preservação de dados ausentes",
            "Colunas e registros sem preenchimento foram mantidos para preservar "
            "a estrutura original e evidenciar lacunas de informação. "
            "Caso necessário, esses campos podem ser facilmente filtrados ou "
            "removidos conforme os objetivos da análise."
        ),
        (
            "Abas de ocorrências",
            "Defeitos_Graves e Acoes_Imediatas são recortes da aba Checklist, "
            "não registros adicionais."
        ),
        (
            "Interpretação",
            "A ausência de resultado não representa, por si só, confirmação de defeito "
            "ou de condição satisfatória."
        ),

        ("COLUNAS DO CHECKLIST", ""),
    ]

    rows.extend(checklist_columns)

    missing_columns = datasets["Dados_Ausentes"].columns

    if "checklist_item_missing_value" in missing_columns:
        rows.append((
            "checklist_item_missing_value",
            "Indica ausência de resultado no item de checklist."
        ))

    if "notes_without_value" in missing_columns:
        rows.append((
            "notes_without_value",
            "Indica observação preenchida sem resultado correspondente."
        ))

    if "is_impactful" in missing_columns:
        rows.append((
            "is_impactful",
            "Indicador utilizado na identificação dos registros relevantes "
            "para revisão."
        ))

    return pd.DataFrame(rows, columns=["Campo", "Descrição"])


def format_worksheet(ws, readme=False):
    # Header formatting.
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="263746"
    )

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )
        cell.alignment = Alignment(
            vertical="center",
            wrap_text=True
        )

    ws.row_dimensions[1].height = 32

    # Freeze header row and enable filters.
    ws.freeze_panes = "A2"

    if not readme:
        ws.auto_filter.ref = ws.dimensions

    # Adjust column widths.
    for column_cells in ws.columns:
        column_letter = get_column_letter(
            column_cells[0].column
        )

        max_length = max(
            len(str(cell.value))
            if cell.value is not None else 0
            for cell in column_cells
        )

        ws.column_dimensions[column_letter].width = min(
            max(max_length + 2, 12),
            45
        )

    # Wrap long text fields.
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

    if readme:
        ws.column_dimensions["A"].width = 34
        ws.column_dimensions["B"].width = 100

        for row in range(2, ws.max_row + 1):
            ws.row_dimensions[row].height = 32

            label = ws.cell(row=row, column=1).value

            if label in {
                "FINALIDADE",
                "ORGANIZAÇÃO DAS ABAS",
                "ORIENTAÇÕES",
                "COLUNAS DO CHECKLIST",
            }:
                for cell in ws[row]:
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="DCE6F1"
                    )
                    cell.font = Font(bold=True)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    datasets = load_datasets()
    readme = create_readme(datasets)

    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl"
    ) as writer:

        # README first.
        readme.to_excel(
            writer,
            sheet_name="README",
            index=False
        )

        # Data worksheets.
        for sheet_name, df in datasets.items():
            df.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False
            )

        # Apply formatting.
        for ws in writer.book.worksheets:
            format_worksheet(
                ws,
                readme=(ws.title == "README")
            )

    print("\nWorkbook successfully created.")
    print(f"Output: {OUTPUT_FILE}")

    for sheet_name, df in datasets.items():
        print(
            f"{sheet_name}: "
            f"{df.shape[0]} rows × {df.shape[1]} columns"
        )


if __name__ == "__main__":
    main()