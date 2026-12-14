"""
Data cleaning and standardization utilities for healthcare Excel sheets.

Performs transparent, non-destructive cleaning:
- Normalizes column names (removes trailing/leading/extra spaces like `Age Group `)
- Trims whitespace in string columns without turning missing values into `'nan'`
- Converts known date and numeric/currency columns cleanly
- Reports missing values and duplicate rows without silently deleting records
"""

import re
from typing import Any, Dict, List, Tuple
import pandas as pd

# Primary key column expected for each standardized sheet
PRIMARY_KEY_COLUMNS = {
    "patient": "Patient ID",
    "doctor": "Doctor ID",
    "visit": "Visit ID",
    "treatment": "Treatment ID",
    "lab_test": "Lab Result ID",
    "department": "Department ID",
    "billing": "Bill ID",
}

# Date columns per standardized sheet
DATE_COLUMNS_BY_SHEET = {
    "patient": ["DateOfBirth", "Registration Date"],
    "doctor": [],
    "visit": ["Visit Date"],
    "treatment": ["Treatment Start Date", "Treatment End Date"],
    "lab_test": ["Test Date"],
    "department": [],
    "billing": ["Bill Date", "Payment Date"],
}

# Numeric / currency columns per standardized sheet
NUMERIC_COLUMNS_BY_SHEET = {
    "patient": ["Age"],
    "doctor": ["Years Of Experience"],
    "visit": ["Visit Year", "Visit Month", "Visit Duration (mins)"],
    "treatment": ["Duration Days", "Direct Treatment Cost ($)", "Total Episode Cost ($)"],
    "lab_test": ["Test Year", "Test Month", "Numeric Result Value"],
    "department": [],
    "billing": ["Amount Billed ($)", "Insurance Covered ($)", "Patient Paid ($)", "Outstanding ($)"],
}


def clean_column_names(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """Strip whitespace and collapse internal spaces in DataFrame column names.

    Returns:
        Tuple[pd.DataFrame, List[str]]: Cleaned DataFrame and list of renamed column notes.
    """
    cleaned_df = df.copy()
    renamed_notes: List[str] = []
    new_columns: List[str] = []

    for col in cleaned_df.columns:
        raw_col = str(col)
        normalized_col = re.sub(r"\s+", " ", raw_col).strip()
        if raw_col != normalized_col:
            renamed_notes.append(f"'{raw_col}' -> '{normalized_col}'")
        new_columns.append(normalized_col)

    cleaned_df.columns = new_columns
    return cleaned_df, renamed_notes


def _clean_numeric_series(series: pd.Series) -> pd.Series:
    """Convert a Series to numeric, stripping currency symbols or commas if needed."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    as_text = (
        series.astype("string")
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(as_text, errors="coerce")


def clean_sheet_dataframe(
    sheet_key: str,
    df: pd.DataFrame,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Clean one healthcare sheet and produce a transparent cleaning report."""
    cleaned_df, renamed_columns = clean_column_names(df)

    # Trim whitespace in text columns while preserving actual missing (NaN/None) values
    for col in cleaned_df.columns:
        if pd.api.types.is_object_dtype(cleaned_df[col]) or pd.api.types.is_string_dtype(cleaned_df[col]):
            # Only strip non-null string values
            mask = cleaned_df[col].notna()
            cleaned_df.loc[mask, col] = (
                cleaned_df.loc[mask, col].astype(str).str.strip()
            )
            # Treat empty strings after stripping as missing values
            cleaned_df[col] = cleaned_df[col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    converted_dates: List[str] = []
    for date_col in DATE_COLUMNS_BY_SHEET.get(sheet_key, []):
        if date_col in cleaned_df.columns:
            cleaned_df[date_col] = pd.to_datetime(cleaned_df[date_col], errors="coerce")
            converted_dates.append(date_col)

    converted_numerics: List[str] = []
    for num_col in NUMERIC_COLUMNS_BY_SHEET.get(sheet_key, []):
        if num_col in cleaned_df.columns:
            cleaned_df[num_col] = _clean_numeric_series(cleaned_df[num_col])
            converted_numerics.append(num_col)

    # Identify missing values and duplicates without deleting records
    missing_by_col = {
        col: int(cleaned_df[col].isna().sum())
        for col in cleaned_df.columns
        if int(cleaned_df[col].isna().sum()) > 0
    }
    exact_duplicates = int(cleaned_df.duplicated().sum())

    pk_col = PRIMARY_KEY_COLUMNS.get(sheet_key)
    pk_duplicates = 0
    if pk_col and pk_col in cleaned_df.columns:
        non_null_pk = cleaned_df[pk_col].dropna()
        pk_duplicates = int(non_null_pk.duplicated().sum())

    report = {
        "rows": int(len(cleaned_df)),
        "columns": int(len(cleaned_df.columns)),
        "renamed_columns": renamed_columns,
        "converted_dates": converted_dates,
        "converted_numerics": converted_numerics,
        "missing_values_by_column": missing_by_col,
        "total_missing_cells": int(sum(missing_by_col.values())),
        "exact_duplicate_rows": exact_duplicates,
        "duplicate_primary_keys": pk_duplicates,
    }
    return cleaned_df, report


def clean_all_sheets(
    dataframes: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Dict[str, Any]]]:
    """Clean all recognized healthcare sheets and return cleaned DataFrames and reports."""
    cleaned_sheets: Dict[str, pd.DataFrame] = {}
    cleaning_reports: Dict[str, Dict[str, Any]] = {}

    for sheet_key, df in dataframes.items():
        cleaned_df, report = clean_sheet_dataframe(sheet_key, df)
        cleaned_sheets[sheet_key] = cleaned_df
        cleaning_reports[sheet_key] = report

    return cleaned_sheets, cleaning_reports
