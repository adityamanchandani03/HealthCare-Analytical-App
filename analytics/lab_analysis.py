"""
Lab test analytics module.

Provides strictly descriptive analytics (volumes, test result distributions,
trends, numeric summary statistics, and ordering doctors). Does NOT perform
or imply clinical diagnoses.
"""

from typing import Any, Dict, Optional
import pandas as pd


def analyze_lab_tests(
    lab_df: pd.DataFrame,
    doctor_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Compute descriptive lab test KPIs, distributions, trends, and ordering volume."""
    if lab_df is None or lab_df.empty:
        return {
            "kpis": {
                "total_lab_tests": 0,
                "unique_test_names": 0,
                "avg_numeric_result": None,
            },
            "common_tests": pd.DataFrame(columns=["Test Name", "Count"]),
            "test_results_distribution": pd.DataFrame(columns=["Test Result", "Count"]),
            "test_trends": pd.DataFrame(columns=["Period", "Test Count"]),
            "numeric_result_summary": pd.DataFrame(columns=["Test Name", "Count", "Mean", "Min", "Max"]),
            "tests_by_doctor": pd.DataFrame(columns=["Doctor", "Test Count"]),
        }

    total_tests = int(len(lab_df))
    unique_tests = (
        int(lab_df["Test Name"].dropna().nunique())
        if "Test Name" in lab_df.columns
        else 0
    )

    avg_numeric = None
    numeric_summary = pd.DataFrame(columns=["Test Name", "Count", "Mean", "Min", "Max"])
    if "Numeric Result Value" in lab_df.columns:
        num_vals = pd.to_numeric(lab_df["Numeric Result Value"], errors="coerce")
        if not num_vals.dropna().empty:
            avg_numeric = round(float(num_vals.dropna().mean()), 2)

        if "Test Name" in lab_df.columns:
            temp = lab_df[["Test Name"]].copy()
            temp["Value"] = num_vals
            temp = temp.dropna(subset=["Test Name", "Value"])
            if not temp.empty:
                numeric_summary = (
                    temp.groupby("Test Name")["Value"]
                    .agg(["count", "mean", "min", "max"])
                    .reset_index()
                    .rename(
                        columns={
                            "count": "Count",
                            "mean": "Mean",
                            "min": "Min",
                            "max": "Max",
                        }
                    )
                    .sort_values("Count", ascending=False)
                    .head(15)
                )
                for col in ["Mean", "Min", "Max"]:
                    numeric_summary[col] = numeric_summary[col].round(2)

    common_tests = pd.DataFrame(columns=["Test Name", "Count"])
    if "Test Name" in lab_df.columns:
        common_tests = (
            lab_df["Test Name"].dropna().astype(str).value_counts().head(15).reset_index()
        )
        common_tests.columns = ["Test Name", "Count"]

    test_results_dist = pd.DataFrame(columns=["Test Result", "Count"])
    if "Test Result" in lab_df.columns:
        test_results_dist = (
            lab_df["Test Result"].dropna().astype(str).value_counts().reset_index()
        )
        test_results_dist.columns = ["Test Result", "Count"]

    test_trends = pd.DataFrame(columns=["Period", "Test Count"])
    if "Test Date" in lab_df.columns:
        dates = pd.to_datetime(lab_df["Test Date"], errors="coerce").dropna()
        if not dates.empty:
            test_trends = (
                dates.dt.to_period("M")
                .astype(str)
                .value_counts()
                .sort_index()
                .reset_index()
            )
            test_trends.columns = ["Period", "Test Count"]

    tests_by_doctor = pd.DataFrame(columns=["Doctor", "Test Count"])
    if "Ordered By (Doctor ID)" in lab_df.columns:
        doc_counts = (
            lab_df["Ordered By (Doctor ID)"]
            .dropna()
            .astype(str)
            .value_counts()
            .head(15)
            .reset_index()
        )
        doc_counts.columns = ["Doctor ID", "Test Count"]
        if (
            doctor_df is not None
            and not doctor_df.empty
            and "Doctor ID" in doctor_df.columns
            and "Doctor Name" in doctor_df.columns
        ):
            doc_lookup = doctor_df[["Doctor ID", "Doctor Name"]].drop_duplicates("Doctor ID").copy()
            doc_lookup["Doctor ID"] = doc_lookup["Doctor ID"].astype(str)
            merged = doc_counts.merge(doc_lookup, on="Doctor ID", how="left")
            merged["Doctor"] = merged["Doctor Name"].fillna(merged["Doctor ID"])
            tests_by_doctor = merged[["Doctor", "Test Count"]]
        else:
            tests_by_doctor = doc_counts.rename(columns={"Doctor ID": "Doctor"})

    return {
        "kpis": {
            "total_lab_tests": total_tests,
            "unique_test_names": unique_tests,
            "avg_numeric_result": avg_numeric,
        },
        "common_tests": common_tests,
        "test_results_distribution": test_results_dist,
        "test_trends": test_trends,
        "numeric_result_summary": numeric_summary,
        "tests_by_doctor": tests_by_doctor,
    }
