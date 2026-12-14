"""
Diagnosis analytics module.

Analyzes top diagnoses, frequency, trends over time, and demographic
breakdowns (by gender and age group) using safe many-to-one lookups.
"""

from typing import Any, Dict, Optional
import pandas as pd


def analyze_diagnoses(
    visit_df: pd.DataFrame,
    patient_df: Optional[pd.DataFrame] = None,
    top_n: int = 15,
) -> Dict[str, Any]:
    """Compute diagnosis frequency, time trends, and gender/age-group breakdowns."""
    if visit_df is None or visit_df.empty or "Diagnosis" not in visit_df.columns:
        return {
            "kpis": {
                "total_diagnosed_visits": 0,
                "unique_diagnoses": 0,
                "top_diagnosis": "—",
            },
            "top_diagnoses": pd.DataFrame(columns=["Diagnosis", "Count"]),
            "diagnosis_trends": pd.DataFrame(columns=["Period", "Diagnosis", "Count"]),
            "diagnosis_by_gender": pd.DataFrame(columns=["Diagnosis", "Gender", "Count"]),
            "diagnosis_by_age_group": pd.DataFrame(columns=["Diagnosis", "Age Group", "Count"]),
        }

    diag_visits = visit_df[visit_df["Diagnosis"].notna()].copy()
    diag_visits["Diagnosis"] = diag_visits["Diagnosis"].astype(str).str.strip()

    total_diagnosed = int(len(diag_visits))
    unique_diagnoses = int(diag_visits["Diagnosis"].nunique())

    top_diagnoses = (
        diag_visits["Diagnosis"]
        .value_counts()
        .head(top_n)
        .reset_index()
    )
    top_diagnoses.columns = ["Diagnosis", "Count"]

    top_diag_name = str(top_diagnoses.iloc[0]["Diagnosis"]) if not top_diagnoses.empty else "—"

    # Monthly trend for top 5 diagnoses
    diagnosis_trends = pd.DataFrame(columns=["Period", "Diagnosis", "Count"])
    if "Visit Date" in diag_visits.columns and not top_diagnoses.empty:
        top_5 = set(top_diagnoses["Diagnosis"].head(5))
        trend_subset = diag_visits[diag_visits["Diagnosis"].isin(top_5)].copy()
        trend_subset["Visit Date"] = pd.to_datetime(trend_subset["Visit Date"], errors="coerce")
        trend_subset = trend_subset.dropna(subset=["Visit Date"])
        if not trend_subset.empty:
            trend_subset["Period"] = trend_subset["Visit Date"].dt.to_period("M").astype(str)
            diagnosis_trends = (
                trend_subset.groupby(["Period", "Diagnosis"])
                .size()
                .reset_index(name="Count")
                .sort_values("Period")
            )

    # Safe many-to-one demographic enrichment from deduplicated patient_df
    diagnosis_by_gender = pd.DataFrame(columns=["Diagnosis", "Gender", "Count"])
    diagnosis_by_age_group = pd.DataFrame(columns=["Diagnosis", "Age Group", "Count"])

    if (
        patient_df is not None
        and not patient_df.empty
        and "Patient ID" in diag_visits.columns
        and "Patient ID" in patient_df.columns
    ):
        top_10 = set(top_diagnoses["Diagnosis"].head(10))
        subset = diag_visits[diag_visits["Diagnosis"].isin(top_10)]
        demo_cols = [c for c in ["Patient ID", "Gender", "Age Group"] if c in patient_df.columns]
        if len(demo_cols) > 1:
            patient_lookup = patient_df[demo_cols].drop_duplicates("Patient ID")
            enriched = subset.merge(patient_lookup, on="Patient ID", how="left")

            if "Gender" in enriched.columns:
                diagnosis_by_gender = (
                    enriched.dropna(subset=["Gender"])
                    .groupby(["Diagnosis", "Gender"])
                    .size()
                    .reset_index(name="Count")
                )

            if "Age Group" in enriched.columns:
                diagnosis_by_age_group = (
                    enriched.dropna(subset=["Age Group"])
                    .groupby(["Diagnosis", "Age Group"])
                    .size()
                    .reset_index(name="Count")
                )

    return {
        "kpis": {
            "total_diagnosed_visits": total_diagnosed,
            "unique_diagnoses": unique_diagnoses,
            "top_diagnosis": top_diag_name,
        },
        "top_diagnoses": top_diagnoses,
        "diagnosis_trends": diagnosis_trends,
        "diagnosis_by_gender": diagnosis_by_gender,
        "diagnosis_by_age_group": diagnosis_by_age_group,
    }
