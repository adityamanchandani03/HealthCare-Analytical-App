"""
Interactive healthcare analysis pages for the User Dashboard.

Connects the eight pure analytics modules (`analytics/`) with reusable Plotly
charts (`visualizations/charts.py`) and filtered session DataFrames.
"""

from typing import Dict, Optional
import pandas as pd
import streamlit as st

from analytics.billing_analysis import analyze_billing
from analytics.combined_analysis import analyze_combined
from analytics.diagnosis_analysis import analyze_diagnoses
from analytics.doctor_analysis import analyze_doctors
from analytics.lab_analysis import analyze_lab_tests
from analytics.patient_analysis import analyze_patients
from analytics.treatment_analysis import analyze_treatments
from analytics.visit_analysis import analyze_visits
from authentication.role_manager import require_user
from visualizations import charts


def _require_loaded_data(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> bool:
    """Return True if healthcare DataFrames are available, else show guidance."""
    if not isinstance(filtered_data, dict) or not filtered_data:
        st.info("Please upload a healthcare Excel workbook on the **Upload Dataset** page first.")
        return False
    return True


def render_patient_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Patient Demographics Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Patient Demographics Analysis")
    res = analyze_patients(filtered_data.get("patient", pd.DataFrame()))
    kpis = res["kpis"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Patients", f"{kpis['total_patients']:,}")
    c2.metric("Average Age", f"{kpis['avg_age']}" if kpis["avg_age"] is not None else "—")
    c3.metric("Median Age", f"{kpis['median_age']}" if kpis["median_age"] is not None else "—")
    c4.metric("Active Patients", f"{kpis['active_patients']:,}")

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["gender_distribution"], "Gender", "Count", "Gender Distribution", hole=0.45)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["age_group_distribution"], "Age Group", "Count", "Age Group Distribution")
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_histogram(res["age_series"], "Age Distribution", xaxis_title="Age")
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["blood_type_distribution"], "Blood Type", "Count", "Blood Type Distribution")
        )

    col_e, col_f = st.columns(2)
    with col_e:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["patient_status_distribution"], "Patient Status", "Count", "Patient Status")
        )
    with col_f:
        charts.render_chart_or_empty(
            charts.create_line_chart(res["registration_trends"], "Period", "Registrations", "Patient Registration Trends")
        )


def render_visit_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Visit Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Visit Analysis")
    res = analyze_visits(filtered_data.get("visit", pd.DataFrame()))
    kpis = res["kpis"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Visits", f"{kpis['total_visits']:,}")
    c2.metric("Unique Patients Visited", f"{kpis['unique_patients']:,}")
    c3.metric(
        "Avg Visit Duration (mins)",
        f"{kpis['avg_duration_mins']}" if kpis["avg_duration_mins"] is not None else "—",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_line_chart(res["visit_trends"], "Period", "Visits", "Monthly Visit Trends")
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["visits_by_year"], "Visit Year", "Count", "Visits by Year")
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["visit_type_distribution"], "Visit Type", "Count", "Visit Type Distribution", hole=0.4)
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["visit_status_distribution"], "Visit Status", "Count", "Visit Status Distribution")
        )

    charts.render_chart_or_empty(
        charts.create_bar_chart(res["visits_by_month"], "Month", "Count", "Visits by Month (1–12)")
    )


def render_doctor_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Doctor Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Doctor Analysis")
    res = analyze_doctors(
        filtered_data.get("doctor", pd.DataFrame()),
        filtered_data.get("visit", pd.DataFrame()),
        filtered_data.get("department", pd.DataFrame()),
    )
    kpis = res["kpis"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Doctors", f"{kpis['total_doctors']:,}")
    c2.metric(
        "Avg Experience (Years)",
        f"{kpis['avg_experience_years']}" if kpis["avg_experience_years"] is not None else "—",
    )
    c3.metric(
        "Avg Visits per Doctor",
        f"{kpis['avg_visits_per_doctor']}" if kpis["avg_visits_per_doctor"] is not None else "—",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["doctors_by_specialty"], "Specialty", "Count", "Doctors by Specialty", horizontal=True)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["doctors_by_department"], "Department", "Count", "Doctors by Department")
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_histogram(res["experience_series"], "Doctor Experience Distribution", xaxis_title="Years Of Experience")
        )
    with col_d:
        top_workload = res["doctor_workload"].head(15)
        charts.render_chart_or_empty(
            charts.create_bar_chart(top_workload, "Doctor", "Visit Count", "Top 15 Doctors by Visit Workload", horizontal=True)
        )

    if not res["doctor_workload"].empty:
        with st.expander("View Full Doctor Workload Table"):
            st.dataframe(res["doctor_workload"], use_container_width=True, hide_index=True)


def render_diagnosis_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Diagnosis Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Diagnosis Analysis")
    res = analyze_diagnoses(
        filtered_data.get("visit", pd.DataFrame()),
        filtered_data.get("patient", pd.DataFrame()),
    )
    kpis = res["kpis"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Diagnosed Visits", f"{kpis['total_diagnosed_visits']:,}")
    c2.metric("Unique Diagnoses", f"{kpis['unique_diagnoses']:,}")
    c3.metric("Most Common Diagnosis", kpis["top_diagnosis"])

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["top_diagnoses"], "Diagnosis", "Count", "Top 15 Diagnoses", horizontal=True)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_line_chart(res["diagnosis_trends"], "Period", "Count", "Top 5 Diagnoses Over Time", color="Diagnosis")
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["diagnosis_by_gender"], "Diagnosis", "Count", "Top Diagnoses by Gender", color="Gender")
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["diagnosis_by_age_group"], "Diagnosis", "Count", "Top Diagnoses by Age Group", color="Age Group")
        )


def render_treatment_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Treatment Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Treatment Analysis")
    res = analyze_treatments(filtered_data.get("treatment", pd.DataFrame()))
    kpis = res["kpis"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Treatments", f"{kpis['total_treatments']:,}")
    c2.metric("Avg Duration (Days)", f"{kpis['avg_duration_days']}" if kpis["avg_duration_days"] is not None else "—")
    c3.metric("Total Direct Cost", f"${kpis['total_direct_cost']:,.2f}")
    c4.metric("Total Episode Cost", f"${kpis['total_episode_cost']:,.2f}")

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["treatment_types"], "Treatment Type", "Count", "Treatment Types", hole=0.4)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["treatment_outcomes"], "Outcome", "Count", "Treatment Outcomes")
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["common_treatments"], "Treatment Name", "Count", "Top 15 Treatments", horizontal=True)
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["cost_by_treatment_type"], "Treatment Type", "Total Episode Cost ($)", "Episode Cost by Treatment Type")
        )

    charts.render_chart_or_empty(
        charts.create_bar_chart(res["treatment_status"], "Status", "Count", "Treatment Status Distribution")
    )


def render_lab_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Lab Test Analysis (strictly descriptive)."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Lab Test Analysis")
    st.caption("Note: Lab test analytics are presented as descriptive statistics only and do not represent clinical diagnoses.")

    res = analyze_lab_tests(
        filtered_data.get("lab_test", pd.DataFrame()),
        filtered_data.get("doctor", pd.DataFrame()),
    )
    kpis = res["kpis"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Lab Tests", f"{kpis['total_lab_tests']:,}")
    c2.metric("Unique Test Names", f"{kpis['unique_test_names']:,}")
    c3.metric("Avg Numeric Result", f"{kpis['avg_numeric_result']}" if kpis["avg_numeric_result"] is not None else "—")

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["common_tests"], "Test Name", "Count", "Most Common Lab Tests", horizontal=True)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["test_results_distribution"], "Test Result", "Count", "Test Results Distribution", hole=0.45)
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_line_chart(res["test_trends"], "Period", "Test Count", "Lab Test Volume Over Time")
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["tests_by_doctor"], "Doctor", "Test Count", "Top Ordering Doctors", horizontal=True)
        )

    if not res["numeric_result_summary"].empty:
        st.subheader("Numeric Lab Result Summary (Descriptive)")
        st.dataframe(res["numeric_result_summary"], use_container_width=True, hide_index=True)


def render_billing_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Billing Analysis."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Billing Analysis")
    res = analyze_billing(filtered_data.get("billing", pd.DataFrame()))
    kpis = res["kpis"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Billed", f"${kpis['total_billed']:,.2f}")
    c2.metric("Insurance Covered", f"${kpis['total_insurance_covered']:,.2f}")
    c3.metric("Patient Paid", f"${kpis['total_patient_paid']:,.2f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Outstanding Balance", f"${kpis['total_outstanding']:,.2f}")
    c5.metric("Total Bills", f"{kpis['total_bills']:,}")
    c6.metric("Collection Rate", f"{kpis['collection_rate_pct']}%")

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_pie_chart(res["payment_status_distribution"], "Payment Status", "Bill Count", "Payment Status Breakdown", hole=0.45)
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_histogram(res["billed_amount_series"], "Billed Amount Distribution", xaxis_title="Amount Billed ($)")
        )

    if not res["revenue_trends"].empty:
        rev_melted = res["revenue_trends"].melt(
            id_vars="Period",
            value_vars=["Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"],
            var_name="Metric",
            value_name="Amount ($)",
        )
        charts.render_chart_or_empty(
            charts.create_line_chart(rev_melted, "Period", "Amount ($)", "Monthly Revenue & Coverage Trends", color="Metric")
        )


def render_combined_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render Combined Medical Insights using safe pre-aggregated joins."""
    if not require_user() or not _require_loaded_data(filtered_data):
        return

    st.header("Combined Medical Insights")
    st.caption("Computed using validated table relationships and pre-aggregated joins to prevent duplicate counting.")

    res = analyze_combined(filtered_data)

    col_a, col_b = st.columns(2)
    with col_a:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["visits_by_age_group"], "Age Group", "Visit Count", "Patient Visits by Age Group")
        )
    with col_b:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["workload_by_specialty"], "Specialty", "Visit Count", "Doctor Workload by Specialty", horizontal=True)
        )

    col_c, col_d = st.columns(2)
    with col_c:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["outcomes_by_treatment_type"], "Treatment Type", "Count", "Treatment Outcomes by Type", color="Outcome")
        )
    with col_d:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["billing_by_visit_type"], "Visit Type", "Total Billed ($)", "Total Billing by Visit Type")
        )

    col_e, col_f = st.columns(2)
    with col_e:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["lab_tests_by_diagnosis"], "Diagnosis", "Lab Test Count", "Lab Tests by Diagnosis (Top 15)", horizontal=True)
        )
    with col_f:
        charts.render_chart_or_empty(
            charts.create_bar_chart(res["department_visit_activity"], "Department", "Visit Count", "Department-wise Visit Activity")
        )
