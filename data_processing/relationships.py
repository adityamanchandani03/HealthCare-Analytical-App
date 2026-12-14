"""
Relational integrity validation across the seven healthcare sheets.

Validates primary/foreign-key alignment without performing unsafe many-to-many
merges that could multiply rows and distort analytics totals.
"""

from typing import Any, Dict, List
import pandas as pd


RELATIONSHIP_SPECS = [
    ("Visit -> Patient", "visit", "Patient ID", "patient", "Patient ID"),
    ("Visit -> Doctor", "visit", "Doctor ID", "doctor", "Doctor ID"),
    ("Doctor -> Department", "doctor", "Department ID", "department", "Department ID"),
    ("Treatment -> Visit", "treatment", "Visit ID", "visit", "Visit ID"),
    ("Lab Test -> Visit", "lab_test", "Visit ID", "visit", "Visit ID"),
    ("Lab Test -> Doctor", "lab_test", "Ordered By (Doctor ID)", "doctor", "Doctor ID"),
    ("Billing -> Visit", "billing", "Visit ID", "visit", "Visit ID"),
    ("Billing -> Patient", "billing", "Patient ID", "patient", "Patient ID"),
]


def check_foreign_key(
    child_df: pd.DataFrame,
    child_col: str,
    parent_df: pd.DataFrame,
    parent_col: str,
    label: str,
    child_name: str,
    parent_name: str,
) -> Dict[str, Any]:
    """Check how many non-null foreign-key values in child_df exist in parent_df."""
    if child_col not in child_df.columns or parent_col not in parent_df.columns:
        return {
            "Relationship": label,
            "Child Table": child_name,
            "Parent Table": parent_name,
            "Foreign Key": child_col,
            "Checked Rows": 0,
            "Matched": 0,
            "Unmatched": 0,
            "Match Rate (%)": 0.0,
            "Sample Unmatched IDs": "Column not present",
            "Status": "Skipped",
        }

    child_keys = child_df[child_col].dropna().astype(str).str.strip()
    parent_keys = set(parent_df[parent_col].dropna().astype(str).str.strip())

    total_checked = int(len(child_keys))
    if total_checked == 0:
        return {
            "Relationship": label,
            "Child Table": child_name,
            "Parent Table": parent_name,
            "Foreign Key": child_col,
            "Checked Rows": 0,
            "Matched": 0,
            "Unmatched": 0,
            "Match Rate (%)": 100.0,
            "Sample Unmatched IDs": "—",
            "Status": "Valid",
        }

    matched_mask = child_keys.isin(parent_keys)
    matched_count = int(matched_mask.sum())
    unmatched_series = child_keys[~matched_mask]
    unmatched_count = int(len(unmatched_series))
    match_rate = round((matched_count / total_checked) * 100.0, 2)

    sample_unmatched = ", ".join(unmatched_series.unique()[:5].tolist()) if unmatched_count > 0 else "—"
    status = "Valid" if unmatched_count == 0 else "Warning"

    return {
        "Relationship": label,
        "Child Table": child_name,
        "Parent Table": parent_name,
        "Foreign Key": child_col,
        "Checked Rows": total_checked,
        "Matched": matched_count,
        "Unmatched": unmatched_count,
        "Match Rate (%)": match_rate,
        "Sample Unmatched IDs": sample_unmatched,
        "Status": status,
    }


def validate_relationships(dataframes: Dict[str, pd.DataFrame]) -> List[Dict[str, Any]]:
    """Validate all eight healthcare relationships across loaded DataFrames."""
    results: List[Dict[str, Any]] = []

    for label, child_key, child_col, parent_key, parent_col in RELATIONSHIP_SPECS:
        if child_key not in dataframes or parent_key not in dataframes:
            results.append(
                {
                    "Relationship": label,
                    "Child Table": child_key,
                    "Parent Table": parent_key,
                    "Foreign Key": child_col,
                    "Checked Rows": 0,
                    "Matched": 0,
                    "Unmatched": 0,
                    "Match Rate (%)": 0.0,
                    "Sample Unmatched IDs": "Sheet missing",
                    "Status": "Skipped",
                }
            )
            continue

        results.append(
            check_foreign_key(
                child_df=dataframes[child_key],
                child_col=child_col,
                parent_df=dataframes[parent_key],
                parent_col=parent_col,
                label=label,
                child_name=child_key,
                parent_name=parent_key,
            )
        )

    return results
