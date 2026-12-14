"""
Treatment analytics module.

Computes treatment volume, types, common treatments, statuses, outcomes,
durations, and direct/episode costs from the `treatment` sheet.
"""

from typing import Any, Dict
import pandas as pd


def _value_counts_df(df: pd.DataFrame, column: str, label: str, top_n: int | None = None) -> pd.DataFrame:
    """Return a clean two-column value-counts DataFrame."""
    if column not in df.columns or df.empty:
        return pd.DataFrame(columns=[label, "Count"])
    counts = df[column].dropna().astype(str).value_counts()
    if top_n is not None:
        counts = counts.head(top_n)
    out = counts.reset_index()
    out.columns = [label, "Count"]
    return out


def analyze_treatments(treatment_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute treatment KPIs, outcome distributions, and cost breakdowns."""
    if treatment_df is None or treatment_df.empty:
        return {
            "kpis": {
                "total_treatments": 0,
                "avg_duration_days": None,
                "total_direct_cost": 0.0,
                "total_episode_cost": 0.0,
                "avg_episode_cost": 0.0,
            },
            "treatment_types": pd.DataFrame(columns=["Treatment Type", "Count"]),
            "common_treatments": pd.DataFrame(columns=["Treatment Name", "Count"]),
            "treatment_status": pd.DataFrame(columns=["Status", "Count"]),
            "treatment_outcomes": pd.DataFrame(columns=["Outcome", "Count"]),
            "cost_by_treatment_type": pd.DataFrame(
                columns=["Treatment Type", "Total Episode Cost ($)", "Avg Episode Cost ($)"]
            ),
        }

    total_treatments = int(len(treatment_df))

    avg_duration = None
    if "Duration Days" in treatment_df.columns:
        dur = pd.to_numeric(treatment_df["Duration Days"], errors="coerce").dropna()
        if not dur.empty:
            avg_duration = round(float(dur.mean()), 1)

    total_direct_cost = 0.0
    if "Direct Treatment Cost ($)" in treatment_df.columns:
        direct = pd.to_numeric(treatment_df["Direct Treatment Cost ($)"], errors="coerce").dropna()
        total_direct_cost = round(float(direct.sum()), 2)

    total_episode_cost = 0.0
    avg_episode_cost = 0.0
    cost_by_type = pd.DataFrame(
        columns=["Treatment Type", "Total Episode Cost ($)", "Avg Episode Cost ($)"]
    )
    if "Total Episode Cost ($)" in treatment_df.columns:
        ep = pd.to_numeric(treatment_df["Total Episode Cost ($)"], errors="coerce")
        total_episode_cost = round(float(ep.dropna().sum()), 2)
        if not ep.dropna().empty:
            avg_episode_cost = round(float(ep.dropna().mean()), 2)

        if "Treatment Type" in treatment_df.columns:
            temp = treatment_df[["Treatment Type"]].copy()
            temp["Cost"] = ep
            temp = temp.dropna(subset=["Treatment Type", "Cost"])
            if not temp.empty:
                cost_by_type = (
                    temp.groupby("Treatment Type")["Cost"]
                    .agg(["sum", "mean"])
                    .reset_index()
                    .rename(
                        columns={
                            "sum": "Total Episode Cost ($)",
                            "mean": "Avg Episode Cost ($)",
                        }
                    )
                    .sort_values("Total Episode Cost ($)", ascending=False)
                )
                cost_by_type["Total Episode Cost ($)"] = cost_by_type["Total Episode Cost ($)"].round(2)
                cost_by_type["Avg Episode Cost ($)"] = cost_by_type["Avg Episode Cost ($)"].round(2)

    return {
        "kpis": {
            "total_treatments": total_treatments,
            "avg_duration_days": avg_duration,
            "total_direct_cost": total_direct_cost,
            "total_episode_cost": total_episode_cost,
            "avg_episode_cost": avg_episode_cost,
        },
        "treatment_types": _value_counts_df(treatment_df, "Treatment Type", "Treatment Type"),
        "common_treatments": _value_counts_df(treatment_df, "Treatment Name", "Treatment Name", top_n=15),
        "treatment_status": _value_counts_df(treatment_df, "Status", "Status"),
        "treatment_outcomes": _value_counts_df(treatment_df, "Outcome", "Outcome"),
        "cost_by_treatment_type": cost_by_type,
    }
