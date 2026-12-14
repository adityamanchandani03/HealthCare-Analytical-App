"""
Combined cross-table healthcare insights module.

Uses validated foreign-key relationships and pre-aggregates fact tables before
joining so many-to-one lookups never multiply rows or inflate totals.
"""

from typing import Any, Dict
import pandas as pd


def analyze_combined(dataframes: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """Compute cross-sheet healthcare insights safely."""
    patient_df = dataframes.get("patient", pd.DataFrame())
    doctor_df = dataframes.get("doctor", pd.DataFrame())
    visit_df = dataframes.get("visit", pd.DataFrame())
    treatment_df = dataframes.get("treatment", pd.DataFrame())
    lab_df = dataframes.get("lab_test", pd.DataFrame())
    department_df = dataframes.get("department", pd.DataFrame())
    billing_df = dataframes.get("billing", pd.DataFrame())

    # 1. Visits by Age Group (Visit -> deduplicated Patient)
    visits_by_age_group = pd.DataFrame(columns=["Age Group", "Visit Count"])
    if (
        not visit_df.empty
        and not patient_df.empty
        and "Patient ID" in visit_df.columns
        and "Patient ID" in patient_df.columns
        and "Age Group" in patient_df.columns
    ):
        p_lookup = patient_df[["Patient ID", "Age Group"]].drop_duplicates("Patient ID")
        merged = visit_df[["Visit ID", "Patient ID"]].merge(p_lookup, on="Patient ID", how="left")
        visits_by_age_group = (
            merged["Age Group"].dropna().astype(str).value_counts().reset_index()
        )
        visits_by_age_group.columns = ["Age Group", "Visit Count"]

    # 2. Doctor Workload by Specialty (pre-aggregate Visit by Doctor ID -> Doctor)
    workload_by_specialty = pd.DataFrame(columns=["Specialty", "Visit Count"])
    if (
        not visit_df.empty
        and not doctor_df.empty
        and "Doctor ID" in visit_df.columns
        and "Doctor ID" in doctor_df.columns
        and "Specialty" in doctor_df.columns
    ):
        v_counts = visit_df.groupby("Doctor ID").size().reset_index(name="Visit Count")
        d_lookup = doctor_df[["Doctor ID", "Specialty"]].drop_duplicates("Doctor ID")
        merged = d_lookup.merge(v_counts, on="Doctor ID", how="left")
        merged["Visit Count"] = merged["Visit Count"].fillna(0).astype(int)
        workload_by_specialty = (
            merged.groupby("Specialty")["Visit Count"]
            .sum()
            .reset_index()
            .sort_values("Visit Count", ascending=False)
        )

    # 3. Treatment Outcomes by Treatment Type (single-table aggregation)
    outcomes_by_type = pd.DataFrame(columns=["Treatment Type", "Outcome", "Count"])
    if (
        not treatment_df.empty
        and "Treatment Type" in treatment_df.columns
        and "Outcome" in treatment_df.columns
    ):
        outcomes_by_type = (
            treatment_df.dropna(subset=["Treatment Type", "Outcome"])
            .groupby(["Treatment Type", "Outcome"])
            .size()
            .reset_index(name="Count")
        )

    # 4. Billing by Visit Type (pre-aggregate Billing by Visit ID -> Visit)
    billing_by_visit_type = pd.DataFrame(
        columns=["Visit Type", "Total Billed ($)", "Avg Billed ($)"]
    )
    if (
        not billing_df.empty
        and not visit_df.empty
        and "Visit ID" in billing_df.columns
        and "Amount Billed ($)" in billing_df.columns
        and "Visit ID" in visit_df.columns
        and "Visit Type" in visit_df.columns
    ):
        b_copy = billing_df[["Visit ID", "Amount Billed ($)"]].copy()
        b_copy["Amount Billed ($)"] = pd.to_numeric(b_copy["Amount Billed ($)"], errors="coerce")
        b_by_visit = (
            b_copy.dropna(subset=["Visit ID", "Amount Billed ($)"])
            .groupby("Visit ID")["Amount Billed ($)"]
            .sum()
            .reset_index()
        )
        v_lookup = visit_df[["Visit ID", "Visit Type"]].drop_duplicates("Visit ID")
        merged = b_by_visit.merge(v_lookup, on="Visit ID", how="left").dropna(subset=["Visit Type"])
        if not merged.empty:
            billing_by_visit_type = (
                merged.groupby("Visit Type")["Amount Billed ($)"]
                .agg(["sum", "mean"])
                .reset_index()
                .rename(columns={"sum": "Total Billed ($)", "mean": "Avg Billed ($)"})
                .sort_values("Total Billed ($)", ascending=False)
            )
            billing_by_visit_type["Total Billed ($)"] = billing_by_visit_type["Total Billed ($)"].round(2)
            billing_by_visit_type["Avg Billed ($)"] = billing_by_visit_type["Avg Billed ($)"].round(2)

    # 5. Lab Tests by Diagnosis (pre-aggregate Lab Test by Visit ID -> Visit)
    labs_by_diagnosis = pd.DataFrame(columns=["Diagnosis", "Lab Test Count"])
    if (
        not lab_df.empty
        and not visit_df.empty
        and "Visit ID" in lab_df.columns
        and "Visit ID" in visit_df.columns
        and "Diagnosis" in visit_df.columns
    ):
        l_counts = lab_df.groupby("Visit ID").size().reset_index(name="Lab Test Count")
        v_lookup = visit_df[["Visit ID", "Diagnosis"]].drop_duplicates("Visit ID")
        merged = l_counts.merge(v_lookup, on="Visit ID", how="left").dropna(subset=["Diagnosis"])
        if not merged.empty:
            labs_by_diagnosis = (
                merged.groupby("Diagnosis")["Lab Test Count"]
                .sum()
                .reset_index()
                .sort_values("Lab Test Count", ascending=False)
                .head(15)
            )

    # 6. Department-wise Visit Activity (Visit -> Doctor -> Department)
    department_visits = pd.DataFrame(columns=["Department", "Visit Count"])
    if (
        not visit_df.empty
        and not doctor_df.empty
        and not department_df.empty
        and "Doctor ID" in visit_df.columns
        and "Doctor ID" in doctor_df.columns
        and "Department ID" in doctor_df.columns
        and "Department ID" in department_df.columns
        and "Department Name" in department_df.columns
    ):
        d_lookup = doctor_df[["Doctor ID", "Department ID"]].drop_duplicates("Doctor ID")
        dept_lookup = department_df[["Department ID", "Department Name"]].drop_duplicates("Department ID")
        v_with_doc = visit_df[["Visit ID", "Doctor ID"]].merge(d_lookup, on="Doctor ID", how="left")
        v_with_dept = v_with_doc.merge(dept_lookup, on="Department ID", how="left")
        department_visits = (
            v_with_dept["Department Name"].dropna().astype(str).value_counts().reset_index()
        )
        department_visits.columns = ["Department", "Visit Count"]

    return {
        "visits_by_age_group": visits_by_age_group,
        "workload_by_specialty": workload_by_specialty,
        "outcomes_by_treatment_type": outcomes_by_type,
        "billing_by_visit_type": billing_by_visit_type,
        "lab_tests_by_diagnosis": labs_by_diagnosis,
        "department_visit_activity": department_visits,
    }
