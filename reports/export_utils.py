"""
Shared export utilities for CSV, Kaleido PNG chart images, and report bundles.

Assembles KPIs, analytical tables, key observations, and Plotly figures from
filtered healthcare DataFrames so PDF, Excel, CSV, and PNG exports stay consistent.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go

from analytics.billing_analysis import analyze_billing
from analytics.combined_analysis import analyze_combined
from analytics.diagnosis_analysis import analyze_diagnoses
from analytics.doctor_analysis import analyze_doctors
from analytics.lab_analysis import analyze_lab_tests
from analytics.patient_analysis import analyze_patients
from analytics.treatment_analysis import analyze_treatments
from analytics.visit_analysis import analyze_visits
from visualizations import charts

MODULE_ORDER = [
    "Patient Demographics",
    "Visit Analysis",
    "Doctor Analysis",
    "Diagnosis Analysis",
    "Treatment Analysis",
    "Lab Test Analysis",
    "Billing Analysis",
    "Combined Insights",
]


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Convert a pandas DataFrame into UTF-8 CSV bytes."""
    if df is None or df.empty:
        return b""
    return df.to_csv(index=False).encode("utf-8")


def figure_to_png_bytes(fig: Optional[go.Figure], width: int = 900, height: int = 480) -> Tuple[Optional[bytes], str]:
    """Export a Plotly Figure to PNG bytes using Kaleido with graceful error handling."""
    if fig is None:
        return None, "No chart figure available to export."
    try:
        img_bytes = fig.to_image(format="png", width=width, height=height, scale=2)
        return img_bytes, ""
    except Exception as exc:
        return None, f"PNG export via Kaleido could not be completed ({type(exc).__name__})."


def build_report_bundle(
    filtered_data: Dict[str, pd.DataFrame],
    active_filters: Optional[Dict[str, List[Any]]] = None,
    dataset_name: str = "Healthcare Dataset",
) -> Dict[str, Any]:
    """Compute all analytical summaries, KPI rows, observations, and figures."""
    p_res = analyze_patients(filtered_data.get("patient", pd.DataFrame()))
    v_res = analyze_visits(filtered_data.get("visit", pd.DataFrame()))
    d_res = analyze_doctors(
        filtered_data.get("doctor", pd.DataFrame()),
        filtered_data.get("visit", pd.DataFrame()),
        filtered_data.get("department", pd.DataFrame()),
    )
    diag_res = analyze_diagnoses(
        filtered_data.get("visit", pd.DataFrame()),
        filtered_data.get("patient", pd.DataFrame()),
    )
    t_res = analyze_treatments(filtered_data.get("treatment", pd.DataFrame()))
    l_res = analyze_lab_tests(
        filtered_data.get("lab_test", pd.DataFrame()),
        filtered_data.get("doctor", pd.DataFrame()),
    )
    b_res = analyze_billing(filtered_data.get("billing", pd.DataFrame()))
    c_res = analyze_combined(filtered_data)

    kpi_rows = [
        {"Metric": "Total Patients", "Value": f"{p_res['kpis']['total_patients']:,}"},
        {"Metric": "Average Patient Age", "Value": str(p_res["kpis"]["avg_age"] or "—")},
        {"Metric": "Total Visits", "Value": f"{v_res['kpis']['total_visits']:,}"},
        {"Metric": "Avg Visit Duration (mins)", "Value": str(v_res["kpis"]["avg_duration_mins"] or "—")},
        {"Metric": "Total Doctors", "Value": f"{d_res['kpis']['total_doctors']:,}"},
        {"Metric": "Unique Diagnoses", "Value": f"{diag_res['kpis']['unique_diagnoses']:,}"},
        {"Metric": "Most Common Diagnosis", "Value": str(diag_res["kpis"]["top_diagnosis"])},
        {"Metric": "Total Treatments", "Value": f"{t_res['kpis']['total_treatments']:,}"},
        {"Metric": "Total Episode Cost ($)", "Value": f"${t_res['kpis']['total_episode_cost']:,.2f}"},
        {"Metric": "Total Lab Tests", "Value": f"{l_res['kpis']['total_lab_tests']:,}"},
        {"Metric": "Total Billed ($)", "Value": f"${b_res['kpis']['total_billed']:,.2f}"},
        {"Metric": "Total Outstanding ($)", "Value": f"${b_res['kpis']['total_outstanding']:,.2f}"},
        {"Metric": "Billing Collection Rate (%)", "Value": f"{b_res['kpis']['collection_rate_pct']}%"},
    ]
    kpi_df = pd.DataFrame(kpi_rows)

    observations = [
        f"Dataset contains {p_res['kpis']['total_patients']:,} patients, {v_res['kpis']['total_visits']:,} visits, and {d_res['kpis']['total_doctors']:,} doctors under current filters.",
        f"Most frequent diagnosis recorded is '{diag_res['kpis']['top_diagnosis']}' across {diag_res['kpis']['unique_diagnoses']:,} distinct diagnoses.",
        f"Total billed amount is ${b_res['kpis']['total_billed']:,.2f} with ${b_res['kpis']['total_outstanding']:,.2f} outstanding ({b_res['kpis']['collection_rate_pct']}% collected).",
        f"Total treatments recorded: {t_res['kpis']['total_treatments']:,} (Total Episode Cost: ${t_res['kpis']['total_episode_cost']:,.2f}).",
    ]

    modules: Dict[str, Dict[str, Any]] = {
        "Patient Demographics": {
            "tables": {
                "Gender Distribution": p_res["gender_distribution"],
                "Age Group Distribution": p_res["age_group_distribution"],
                "Blood Type Distribution": p_res["blood_type_distribution"],
                "Patient Status": p_res["patient_status_distribution"],
            },
            "chart": charts.create_bar_chart(
                p_res["age_group_distribution"], "Age Group", "Count", "Patient Age Group Distribution"
            ),
        },
        "Visit Analysis": {
            "tables": {
                "Visits by Year": v_res["visits_by_year"],
                "Visit Type Distribution": v_res["visit_type_distribution"],
                "Visit Status Distribution": v_res["visit_status_distribution"],
                "Monthly Visit Trends": v_res["visit_trends"],
            },
            "chart": charts.create_line_chart(
                v_res["visit_trends"], "Period", "Visits", "Monthly Visit Trends"
            ),
        },
        "Doctor Analysis": {
            "tables": {
                "Doctors by Specialty": d_res["doctors_by_specialty"],
                "Doctors by Department": d_res["doctors_by_department"],
                "Top Doctor Workload": d_res["doctor_workload"].head(20),
            },
            "chart": charts.create_bar_chart(
                d_res["doctors_by_specialty"], "Specialty", "Count", "Doctors by Specialty", horizontal=True
            ),
        },
        "Diagnosis Analysis": {
            "tables": {
                "Top Diagnoses": diag_res["top_diagnoses"],
                "Diagnosis by Gender": diag_res["diagnosis_by_gender"],
                "Diagnosis by Age Group": diag_res["diagnosis_by_age_group"],
            },
            "chart": charts.create_bar_chart(
                diag_res["top_diagnoses"], "Diagnosis", "Count", "Top 15 Diagnoses", horizontal=True
            ),
        },
        "Treatment Analysis": {
            "tables": {
                "Treatment Types": t_res["treatment_types"],
                "Treatment Outcomes": t_res["treatment_outcomes"],
                "Episode Cost by Type": t_res["cost_by_treatment_type"],
            },
            "chart": charts.create_bar_chart(
                t_res["treatment_outcomes"], "Outcome", "Count", "Treatment Outcomes"
            ),
        },
        "Lab Test Analysis": {
            "tables": {
                "Common Lab Tests": l_res["common_tests"],
                "Test Results Distribution": l_res["test_results_distribution"],
                "Numeric Result Summary": l_res["numeric_result_summary"],
            },
            "chart": charts.create_bar_chart(
                l_res["common_tests"], "Test Name", "Count", "Most Common Lab Tests", horizontal=True
            ),
        },
        "Billing Analysis": {
            "tables": {
                "Payment Status Breakdown": b_res["payment_status_distribution"],
                "Monthly Revenue Trends": b_res["revenue_trends"],
            },
            "chart": charts.create_bar_chart(
                b_res["payment_status_distribution"], "Payment Status", "Total Billed ($)", "Billing by Payment Status"
            ),
        },
        "Combined Insights": {
            "tables": {
                "Visits by Age Group": c_res["visits_by_age_group"],
                "Workload by Specialty": c_res["workload_by_specialty"],
                "Billing by Visit Type": c_res["billing_by_visit_type"],
                "Department Visit Activity": c_res["department_visit_activity"],
            },
            "chart": charts.create_bar_chart(
                c_res["billing_by_visit_type"], "Visit Type", "Total Billed ($)", "Billing by Visit Type"
            ),
        },
    }

    return {
        "dataset_name": dataset_name or "Healthcare Dataset",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "active_filters": active_filters or {},
        "kpi_df": kpi_df,
        "observations": observations,
        "modules": modules,
    }
