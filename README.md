# Wind Inspection Data Pipeline

A Python-based data processing project developed as part of a technical challenge for a renewable energy engineering internship. The project focuses on transforming wind turbine inspection records into structured datasets, validating data integrity, identifying missing information and priority findings, and preparing outputs for further analysis.

## Project Overview

Inspection records often contain a mixture of structured fields, free-text observations, metadata, and missing values. Organizing this information is an important step toward making inspection results easier to explore, review, and analyze.

This project implements a data processing workflow for wind turbine inspection records, covering:

- **Data exploration and inventory:** inspection of the original dataset and its columns.
- **Data transformation:** separation of inspection metadata and checklist records into structured datasets.
- **Data validation:** checks for structural consistency, record coverage, source traceability, and value preservation.
- **Data review:** support for manually reviewing checklist results and validating the reviewed dataset.
- **Data quality assessment:** identification of missing inspection results and missing notes.
- **Priority record extraction:** separation of severe defects and immediate actions.
- **Data export:** generation of an Excel workbook for inspection review and analysis.

The workflow was developed using Python and Pandas, with an emphasis on traceability and preserving the information contained in the original records.

## Workflow

The project is organized into the following stages:

### 1. Data Exploration and Inventory

The initial scripts inspect the source dataset, examine its structure, and generate a column inventory.

**Main scripts:**
- `explore_data.py`
- `inventory.py`

### 2. Data Transformation

The original inspection dataset is divided into two structured datasets:

- **Inspections:** contains turbine identification, inspection metadata, and fields from sections A and B.
- **Checklist:** converts fields from sections C to Q into a record-oriented structure, preserving the original source column and associated notes.

**Main scripts:**
- `data_utils.py`
- `transform_inspections.py`
- `transform_checklist.py`

### 3. Data Validation

Validation scripts check the consistency of the transformed datasets against the original source, including dimensions, identifiers, source columns, hierarchy, record types, and values.

**Main scripts:**
- `validate_data.py`
- `validate_inspections.py`

### 4. Data Review and Quality Assessment

The checklist dataset can be manually reviewed and saved as `Checklist_review.csv`. A dedicated validation script checks the reviewed dataset's structure, record coverage, identifiers, and allowed result categories.

Additional scripts identify records requiring attention, including missing inspection results and missing notes associated with reported defects.

**Main scripts:**
- `validate_review.py`
- `triage_empty_values.py`
- `triage_missing_notes.py`

### 5. Priority Analysis and Export

The workflow extracts records classified as severe defects or immediate actions. These records, together with the reviewed inspection data and missing-value findings, are used to generate an Excel workbook.

**Main scripts:**
- `export_priority_records.py`
- `export_excel.py`

### 6. Data Inspection

HTML-based views support interactive filtering and inspection of checklist and general inspection records.

**Main scripts:**
- `inspect_checklist.py`
- `inspect_inspections.py`
- `profile_checklist.py`

## Project Structure

```text
wind-inspection-data-pipeline/
│
├── data/
│   ├── raw/
│   │   └── inspection_original.csv
│   │
│   └── processed/
│       ├── Inspections.csv
│       ├── Checklist.csv
│       ├── Checklist_review.csv
│       └── column_inventory.csv
│
├── outputs/
│   ├── Inspecoes_Aerogeradores.xlsx
│   ├── severe_defects.csv
│   ├── immediate_actions.csv
│   ├── impactful_missing_values.csv
│   ├── missing_notes.csv
│   ├── checklist_view.html
│   └── inspections_view.html
│
├── src/
│   ├── __init__.py
│   ├── data_utils.py
│   ├── explore_data.py
│   ├── export_excel.py
│   ├── export_priority_records.py
│   ├── inspect_checklist.py
│   ├── inspect_inspections.py
│   ├── inventory.py
│   ├── profile_checklist.py
│   ├── transform_checklist.py
│   ├── transform_inspections.py
│   ├── triage_empty_values.py
│   ├── triage_missing_notes.py
│   ├── validate_data.py
│   ├── validate_inspections.py
│   └── validate_review.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

*The structure above describes the local project organization. Inspection data and generated outputs are excluded from the public repository.*

## Getting Started

### Requirements

- Python 3.10 or later
- Pandas
- OpenPyXL

### Installation

Clone the repository:

```bash
git clone https://github.com/Acruxjj/wind-inspection-data-pipeline.git
cd wind-inspection-data-pipeline
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows:

```bash
.venv\Scripts\activate
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

### Data Setup

The source inspection dataset is not included in this repository.

To run the workflow, place the authorized source file in:

```text
data/raw/inspection_original.csv
```

The scripts generate intermediate datasets under `data/processed/` and analysis outputs under `outputs/`.

## Running the Workflow

Run commands from the project root directory.

### 1. Generate the column inventory

```bash
python -m src.inventory
```

### 2. Transform the inspection records

```bash
python -m src.transform_inspections
python -m src.transform_checklist
```

### 3. Validate the transformed datasets

```bash
python -m src.validate_data
python -m src.validate_inspections
```

### 4. Review and validate the checklist

After manually reviewing the checklist and saving the result as `data/processed/Checklist_review.csv`, run:

```bash
python -m src.validate_review
```

### 5. Identify records requiring attention

```bash
python -m src.triage_empty_values
python -m src.triage_missing_notes
```

### 6. Extract priority records

```bash
python -m src.export_priority_records
```

### 7. Generate the Excel workbook

```bash
python -m src.export_excel
```

Some scripts are intended for exploratory analysis and can be executed independently when needed.

## Data Quality and Traceability

Data integrity and traceability are central aspects of this project.

The transformation process preserves references to the original source columns, allowing structured records to be traced back to their corresponding inspection fields.

The validation routines address aspects such as:

- Expected dataset dimensions and column structure.
- Turbine identifiers and duplicate records.
- Checklist source-column coverage.
- Preservation of original values and associated notes.
- Consistency of section hierarchy and record classification.
- Completeness and validity of the manually reviewed checklist.

Additional quality-assessment scripts identify missing inspection results and missing notes associated with reported defects.

Manual review is treated as a separate step from automated transformation, allowing inspection records to be examined without silently changing the original source data.

## Technologies

- **Python** — data processing and workflow implementation.
- **Pandas** — data manipulation, transformation, and validation.
- **OpenPyXL** — Excel workbook generation and formatting.
- **HTML** — browser-based data inspection views.
- **Git and GitHub** — version control and project documentation.

## Data Confidentiality

The original inspection dataset, processed inspection records, and generated deliverables are not included in this public repository.

The repository contains the project source code and documentation only. Data files and generated outputs are excluded through `.gitignore` to avoid publishing potentially confidential information.

## Future Development: Relational Database Integration

The current data processing structure provides a foundation for future integration with a relational database. By separating general inspection information from checklist records and preserving source traceability, the pipeline produces structured datasets that can be mapped to relational tables.

A potential next step is to implement a database layer using SQLite, introducing primary and foreign keys, relationships between turbines and inspections, and a structured representation of checklist items and their recorded results. This would extend the project beyond file-based processing, enabling more flexible SQL queries, historical comparisons across inspections, and further analytical applications.

The existing CSV transformation workflow would remain as an intermediate data preparation layer, while database integration would provide an additional layer for structured storage and querying.
