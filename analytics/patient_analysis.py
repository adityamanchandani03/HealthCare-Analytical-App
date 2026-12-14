"""
Patient demographics analytics module.

Computes descriptive KPIs and summary tables from the `patient` sheet
without modifying source data or importing UI dependencies.
"""

from typing import Any, Dict
import pandas as pd


def _value_counts_df(df: pd.DataFrame, column: str, label: str) -> pd.DataFrame:
    """Return a clean two-column value-counts DataFrame for a given column."""
    if column not in df.columns or df.empty:
        return pd.DataFrame(columns=[label, "Count"])
    counts = (
        df[column]
        .dropna()
        .astype(str)
        .value_counts()
        .reset_index()
    )
    counts.columns = [label, "Count"]
    return counts


def analyze_patients(patient_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute patient demographic KPIs and distributions."""
    if patient_df is None or patient_df.empty:
        return {
            "kpis": {
                "total_patients": 0,
                "avg_age": None,
                "median_age": None,
                "active_patients": 0,
            },
            "gender_distribution": pd.DataFrame(columns=["Gender", "Count"]),
            "age_series": pd.Series(dtype="float64"),
            "age_group_distribution": pd.DataFrame(columns=["Age Group", "Count"]),
            "blood_type_distribution": pd.DataFrame(columns=["Blood Type", "Count"]),
            "patient_status_distribution": pd.DataFrame(columns=["Patient Status", "Count"]),
            "registration_trends": pd.DataFrame(columns=["Period", "Registrations"]),
        }

    total_patients = int(len(patient_df))

    avg_age = None
    median_age = None
    age_series = pd.Series(dtype="float64")
    if "Age" in patient_df.columns:
        age_series = pd.to_numeric(patient_df["Age"], errors="coerce").dropna()
        if not age_series.empty:
            avg_age = round(float(age_series.mean()), 1)
            median_age = round(float(age_series.median()), 1)

    active_patients = 0
    if "Patient Status" in patient_df.columns:
        active_patients = int(
            (patient_df["Patient Status"].astype(str).str.lower() == "active").sum()
        )

    reg_trends = pd.DataFrame(columns=["Period", "Registrations"])
    if "Registration Date" in patient_df.columns:
        dates = pd.to_datetime(patient_df["Registration Date"], errors="coerce").dropna()
        if not dates.empty:
            reg_trends = (
                dates.dt.to_period("M")
                .astype(str)
                .value_counts()
                .sort_index()
                .reset_index()
            )
            reg_trends.columns = ["Period", "Registrations"]

    return {
        "kpis": {
            "total_patients": total_patients,
            "avg_age": avg_age,
            "median_age": median_age,
            "active_patients": active_patients,
        },
        "gender_distribution": _value_counts_df(patient_df, "Gender", "Gender"),
        "age_series": age_series,
        "age_group_distribution": _value_counts_df(patient_df, "Age Group", "Age Group"),
        "blood_type_distribution": _value_counts_df(patient_df, "Blood Type", "Blood Type"),
        "patient_status_distribution": _value_counts_df(patient_df, "Patient Status", "Patient Status"),
        "registration_trends": reg_trends,
    }
