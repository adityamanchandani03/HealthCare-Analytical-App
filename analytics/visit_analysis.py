"""
Visit analytics module.

Computes visit volume, year/month breakdowns, visit types, statuses,
average duration, and monthly time trends from the `visit` sheet.
"""

from typing import Any, Dict
import pandas as pd


def _value_counts_df(df: pd.DataFrame, column: str, label: str) -> pd.DataFrame:
    """Return a clean two-column value-counts DataFrame."""
    if column not in df.columns or df.empty:
        return pd.DataFrame(columns=[label, "Count"])
    counts = df[column].dropna().astype(str).value_counts().reset_index()
    counts.columns = [label, "Count"]
    return counts


def analyze_visits(visit_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute visit KPIs, distributions, and time trends."""
    if visit_df is None or visit_df.empty:
        return {
            "kpis": {
                "total_visits": 0,
                "unique_patients": 0,
                "avg_duration_mins": None,
            },
            "visits_by_year": pd.DataFrame(columns=["Visit Year", "Count"]),
            "visits_by_month": pd.DataFrame(columns=["Month", "Count"]),
            "visit_type_distribution": pd.DataFrame(columns=["Visit Type", "Count"]),
            "visit_status_distribution": pd.DataFrame(columns=["Visit Status", "Count"]),
            "visit_trends": pd.DataFrame(columns=["Period", "Visits"]),
        }

    total_visits = int(len(visit_df))
    unique_patients = (
        int(visit_df["Patient ID"].dropna().nunique())
        if "Patient ID" in visit_df.columns
        else 0
    )

    avg_duration = None
    if "Visit Duration (mins)" in visit_df.columns:
        durations = pd.to_numeric(visit_df["Visit Duration (mins)"], errors="coerce").dropna()
        if not durations.empty:
            avg_duration = round(float(durations.mean()), 1)

    visits_by_year = pd.DataFrame(columns=["Visit Year", "Count"])
    if "Visit Year" in visit_df.columns:
        years = pd.to_numeric(visit_df["Visit Year"], errors="coerce").dropna().astype(int)
        if not years.empty:
            visits_by_year = years.value_counts().sort_index().reset_index()
            visits_by_year.columns = ["Visit Year", "Count"]
    elif "Visit Date" in visit_df.columns:
        dates = pd.to_datetime(visit_df["Visit Date"], errors="coerce").dropna()
        if not dates.empty:
            visits_by_year = dates.dt.year.value_counts().sort_index().reset_index()
            visits_by_year.columns = ["Visit Year", "Count"]

    visits_by_month = pd.DataFrame(columns=["Month", "Count"])
    if "Visit Month" in visit_df.columns:
        months = pd.to_numeric(visit_df["Visit Month"], errors="coerce").dropna().astype(int)
        if not months.empty:
            visits_by_month = months.value_counts().sort_index().reset_index()
            visits_by_month.columns = ["Month", "Count"]
    elif "Visit Date" in visit_df.columns:
        dates = pd.to_datetime(visit_df["Visit Date"], errors="coerce").dropna()
        if not dates.empty:
            visits_by_month = dates.dt.month.value_counts().sort_index().reset_index()
            visits_by_month.columns = ["Month", "Count"]

    visit_trends = pd.DataFrame(columns=["Period", "Visits"])
    if "Visit Date" in visit_df.columns:
        dates = pd.to_datetime(visit_df["Visit Date"], errors="coerce").dropna()
        if not dates.empty:
            visit_trends = (
                dates.dt.to_period("M")
                .astype(str)
                .value_counts()
                .sort_index()
                .reset_index()
            )
            visit_trends.columns = ["Period", "Visits"]

    return {
        "kpis": {
            "total_visits": total_visits,
            "unique_patients": unique_patients,
            "avg_duration_mins": avg_duration,
        },
        "visits_by_year": visits_by_year,
        "visits_by_month": visits_by_month,
        "visit_type_distribution": _value_counts_df(visit_df, "Visit Type", "Visit Type"),
        "visit_status_distribution": _value_counts_df(visit_df, "Visit Status", "Visit Status"),
        "visit_trends": visit_trends,
    }
