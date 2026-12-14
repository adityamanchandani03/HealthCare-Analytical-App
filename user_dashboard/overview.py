"""
User Dashboard Overview page for the Healthcare Data Analytics Platform.

Displays top-level KPI cards and summary Plotly visualizations computed from
the user's active (and optionally filtered) healthcare dataset.
"""

from typing import Dict, Optional
import pandas as pd
import streamlit as st

from analytics.billing_analysis import analyze_billing
from analytics.patient_analysis import analyze_patients
from analytics.visit_analysis import analyze_visits
from authentication.role_manager import require_user
from visualizations import charts


def render_user_overview(filtered_data: Optional[Dict[str, pd.DataFrame]] = None) -> None:
    """Render the User Dashboard Overview page."""
    if not require_user():
        return

    st.header("User Dashboard — Overview")

    data = filtered_data if filtered_data is not None else st.session_state.get("healthcare_data")
    dataset_name = st.session_state.get("dataset_name")

    if not isinstance(data, dict) or not data:
        st.info(
            "No healthcare dataset is currently loaded in your session. "
            "Go to **Upload Dataset** in the sidebar to upload your Excel workbook."
        )
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Patients", "—")
        col2.metric("Total Visits", "—")
        col3.metric("Total Doctors", "—")

        col4, col5, col6 = st.columns(3)
        col4.metric("Total Treatments", "—")
        col5.metric("Total Lab Tests", "—")
        col6.metric("Total Billed Amount", "—")
        return

    if dataset_name:
        st.caption(f"Active Dataset: **{dataset_name}**")

    def _row_count(key: str) -> str:
        df = data.get(key)
        return f"{len(df):,}" if isinstance(df, pd.DataFrame) else "—"

    billing_res = analyze_billing(data.get("billing", pd.DataFrame()))
    total_billed = billing_res["kpis"]["total_billed"]

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Patients", _row_count("patient"))
    col2.metric("Total Visits", _row_count("visit"))
    col3.metric("Total Doctors", _row_count("doctor"))

    col4, col5, col6 = st.columns(3)
    col4.metric("Total Treatments", _row_count("treatment"))
    col5.metric("Total Lab Tests", _row_count("lab_test"))
    col6.metric("Total Billed Amount", f"${total_billed:,.2f}")

    st.divider()

    patient_res = analyze_patients(data.get("patient", pd.DataFrame()))
    visit_res = analyze_visits(data.get("visit", pd.DataFrame()))

    c1, c2 = st.columns(2)
    with c1:
        charts.render_chart_or_empty(
            charts.create_pie_chart(
                patient_res["gender_distribution"],
                "Gender",
                "Count",
                "Patient Gender Distribution",
                hole=0.45,
            )
        )
    with c2:
        charts.render_chart_or_empty(
            charts.create_line_chart(
                visit_res["visit_trends"],
                "Period",
                "Visits",
                "Visits Over Time",
            )
        )

    c3, c4 = st.columns(2)
    with c3:
        charts.render_chart_or_empty(
            charts.create_bar_chart(
                visit_res["visit_status_distribution"],
                "Visit Status",
                "Count",
                "Visit Status Distribution",
            )
        )
    with c4:
        charts.render_chart_or_empty(
            charts.create_bar_chart(
                billing_res["payment_status_distribution"],
                "Payment Status",
                "Total Billed ($)",
                "Billing Overview by Payment Status",
            )
        )
