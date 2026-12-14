"""
Schema and data quality validation for uploaded healthcare Excel workbooks.

Validates required sheets, minimum required columns, primary key completeness,
and basic type integrity without rejecting workbooks that include extra columns
or additional sheets.
"""

from typing import Any, Dict, List
import pandas as pd

import config
from data_processing.data_cleaning import PRIMARY_KEY_COLUMNS

# Minimum required columns per standardized sheet
REQUIRED_COLUMNS_BY_SHEET: Dict[str, List[str]] = {
    "patient": ["Patient ID", "Gender"],
    "doctor": ["Doctor ID", "Doctor Name", "Department ID"],
    "visit": ["Visit ID", "Patient ID", "Doctor ID", "Visit Date"],
    "treatment": ["Treatment ID", "Visit ID", "Treatment Type"],
    "lab_test": ["Lab Result ID", "Visit ID", "Test Name"],
    "department": ["Department ID", "Department Name"],
    "billing": ["Bill ID", "Visit ID", "Patient ID", "Amount Billed ($)"],
}


def validate_workbook(
    dataframes: Dict[str, pd.DataFrame],
    loader_meta: Dict[str, Any],
    cleaning_reports: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Validate cleaned healthcare DataFrames and build a structured validation summary."""
    errors: List[str] = []
    warnings: List[str] = []
    sheet_stats: List[Dict[str, Any]] = []
    missing_required_columns_map: Dict[str, List[str]] = {}

    # 1. Check for missing required sheets
    missing_sheets = loader_meta.get("missing_sheets", [])
    if missing_sheets:
        missing_labels = [
            config.EXPECTED_SHEETS.get(key, key) for key in missing_sheets
        ]
        errors.append(
            f"Missing required healthcare sheet(s): {', '.join(missing_labels)}."
        )

    if loader_meta.get("extra_sheets"):
        warnings.append(
            f"Extra non-standard sheet(s) ignored: {', '.join(loader_meta['extra_sheets'])}."
        )

    total_records = 0
    total_missing_cells = 0
    total_duplicates = 0

    # 2. Validate each recognized sheet
    for sheet_key, df in dataframes.items():
        display_name = config.EXPECTED_SHEETS.get(sheet_key, sheet_key)
        row_count = int(len(df))
        col_count = int(len(df.columns))
        total_records += row_count

        if row_count == 0:
            errors.append(f"Sheet '{display_name}' contains 0 data rows.")

        # Required columns check
        required_cols = REQUIRED_COLUMNS_BY_SHEET.get(sheet_key, [])
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            missing_required_columns_map[sheet_key] = missing_cols
            errors.append(
                f"Sheet '{display_name}' is missing required column(s): {', '.join(missing_cols)}."
            )

        # Primary Key completeness & uniqueness check
        pk_col = PRIMARY_KEY_COLUMNS.get(sheet_key)
        if pk_col and pk_col in df.columns:
            null_pk_count = int(df[pk_col].isna().sum())
            if null_pk_count > 0:
                errors.append(
                    f"Sheet '{display_name}' has {null_pk_count} row(s) with missing '{pk_col}'."
                )

        report = cleaning_reports.get(sheet_key, {})
        missing_cells = int(report.get("total_missing_cells", 0))
        exact_dups = int(report.get("exact_duplicate_rows", 0))
        pk_dups = int(report.get("duplicate_primary_keys", 0))

        total_missing_cells += missing_cells
        total_duplicates += exact_dups

        if pk_dups > 0:
            warnings.append(
                f"Sheet '{display_name}' has {pk_dups} duplicate '{pk_col}' value(s)."
            )
        if exact_dups > 0:
            warnings.append(
                f"Sheet '{display_name}' has {exact_dups} exact duplicate row(s)."
            )

        sheet_stats.append(
            {
                "Sheet": display_name,
                "Rows": row_count,
                "Columns": col_count,
                "Missing Cells": missing_cells,
                "Exact Duplicates": exact_dups,
                "Duplicate PKs": pk_dups,
            }
        )

    is_valid = len(errors) == 0

    # Compact summary safe to store in MongoDB `dataset_uploads.validation_summary`
    summary = {
        "recognized_sheets": loader_meta.get("recognized_sheets", []),
        "missing_sheets": missing_sheets,
        "missing_required_columns": missing_required_columns_map,
        "total_missing_cells": total_missing_cells,
        "duplicate_rows_detected": total_duplicates,
        "error_count": len(errors),
        "warning_count": len(warnings),
    }

    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "sheet_stats": sheet_stats,
        "total_records": total_records,
        "summary": summary,
    }
