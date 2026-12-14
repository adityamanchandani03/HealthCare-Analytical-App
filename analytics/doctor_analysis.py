"""
Doctor analytics module.

Computes doctor headcount, specialty and department distributions,
experience statistics, and per-doctor visit workload using pre-aggregated
counts to avoid duplicate joins.
"""

from typing import Any, Dict, Optional
import pandas as pd


def analyze_doctors(
    doctor_df: pd.DataFrame,
    visit_df: Optional[pd.DataFrame] = None,
    department_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Compute doctor workforce KPIs, specialty/department breakdowns, and workload."""
    if doctor_df is None or doctor_df.empty:
        return {
            "kpis": {
                "total_doctors": 0,
                "avg_experience_years": None,
                "avg_visits_per_doctor": None,
            },
            "doctors_by_specialty": pd.DataFrame(columns=["Specialty", "Count"]),
            "doctors_by_department": pd.DataFrame(columns=["Department", "Count"]),
            "experience_series": pd.Series(dtype="float64"),
            "doctor_workload": pd.DataFrame(columns=["Doctor", "Doctor ID", "Specialty", "Visit Count"]),
        }

    total_doctors = int(len(doctor_df))

    exp_series = pd.Series(dtype="float64")
    avg_exp = None
    if "Years Of Experience" in doctor_df.columns:
        exp_series = pd.to_numeric(doctor_df["Years Of Experience"], errors="coerce").dropna()
        if not exp_series.empty:
            avg_exp = round(float(exp_series.mean()), 1)

    doctors_by_specialty = pd.DataFrame(columns=["Specialty", "Count"])
    if "Specialty" in doctor_df.columns:
        doctors_by_specialty = (
            doctor_df["Specialty"].dropna().astype(str).value_counts().reset_index()
        )
        doctors_by_specialty.columns = ["Specialty", "Count"]

    # Map Department ID -> Department Name via deduplicated lookup
    doctors_by_department = pd.DataFrame(columns=["Department", "Count"])
    if "Department ID" in doctor_df.columns:
        doc_dept = doctor_df[["Doctor ID", "Department ID"]].copy()
        if (
            department_df is not None
            and not department_df.empty
            and "Department ID" in department_df.columns
            and "Department Name" in department_df.columns
        ):
            dept_lookup = department_df[["Department ID", "Department Name"]].drop_duplicates("Department ID")
            merged = doc_dept.merge(dept_lookup, on="Department ID", how="left")
            merged["Department"] = merged["Department Name"].fillna(merged["Department ID"].astype(str))
        else:
            merged = doc_dept.assign(Department=doc_dept["Department ID"].astype(str))

        doctors_by_department = merged["Department"].dropna().value_counts().reset_index()
        doctors_by_department.columns = ["Department", "Count"]

    # Pre-aggregate visits by Doctor ID before joining onto doctor_df
    doctor_workload = pd.DataFrame(columns=["Doctor", "Doctor ID", "Specialty", "Visit Count"])
    avg_visits_per_doctor = None
    if visit_df is not None and not visit_df.empty and "Doctor ID" in visit_df.columns:
        visit_counts = (
            visit_df.groupby("Doctor ID", dropna=True)
            .size()
            .reset_index(name="Visit Count")
        )
        cols_to_keep = [c for c in ["Doctor ID", "Doctor Name", "Specialty"] if c in doctor_df.columns]
        doc_base = doctor_df[cols_to_keep].drop_duplicates("Doctor ID")
        workload = doc_base.merge(visit_counts, on="Doctor ID", how="left")
        workload["Visit Count"] = workload["Visit Count"].fillna(0).astype(int)
        if "Doctor Name" in workload.columns:
            workload["Doctor"] = (
                workload["Doctor Name"].astype(str) + " (" + workload["Doctor ID"].astype(str) + ")"
            )
        else:
            workload["Doctor"] = workload["Doctor ID"].astype(str)
        if "Specialty" not in workload.columns:
            workload["Specialty"] = "Unknown"

        doctor_workload = workload[
            ["Doctor", "Doctor ID", "Specialty", "Visit Count"]
        ].sort_values("Visit Count", ascending=False).reset_index(drop=True)
        if not doctor_workload.empty:
            avg_visits_per_doctor = round(float(doctor_workload["Visit Count"].mean()), 1)

    return {
        "kpis": {
            "total_doctors": total_doctors,
            "avg_experience_years": avg_exp,
            "avg_visits_per_doctor": avg_visits_per_doctor,
        },
        "doctors_by_specialty": doctors_by_specialty,
        "doctors_by_department": doctors_by_department,
        "experience_series": exp_series,
        "doctor_workload": doctor_workload,
    }
