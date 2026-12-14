"""
Interactive multi-select filters for the User Dashboard.

Builds filter controls dynamically from the loaded healthcare dataset,
provides a Reset Filters action, and applies filters only to DataFrames that
actually contain the corresponding column.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd
import streamlit as st

# Specification: (filter_key, label, sheet_key, column_name)
FILTER_SPECS: List[Tuple[str, str, str, str]] = [
    ("visit_year", "Visit Year", "visit", "Visit Year"),
    ("visit_month", "Visit Month", "visit", "Visit Month"),
    ("gender", "Gender", "patient", "Gender"),
    ("age_group", "Age Group", "patient", "Age Group"),
    ("patient_status", "Patient Status", "patient", "Patient Status"),
    ("doctor_name", "Doctor", "doctor", "Doctor Name"),
    ("specialty", "Specialty", "doctor", "Specialty"),
    ("department_name", "Department", "department", "Department Name"),
    ("visit_type", "Visit Type", "visit", "Visit Type"),
    ("visit_status", "Visit Status", "visit", "Visit Status"),
    ("diagnosis", "Diagnosis", "visit", "Diagnosis"),
    ("treatment_type", "Treatment Type", "treatment", "Treatment Type"),
    ("lab_test_name", "Lab Test", "lab_test", "Test Name"),
    ("payment_status", "Payment Status", "billing", "Payment Status"),
]


def _get_unique_options(df: pd.DataFrame, col: str) -> List[Any]:
    """Return sorted unique non-null options for a column."""
    if df is None or df.empty or col not in df.columns:
        return []
    vals = df[col].dropna().unique().tolist()
    try:
        return sorted(vals)
    except TypeError:
        return sorted([str(v) for v in vals])


def reset_all_filters() -> None:
    """Clear all interactive filter widget keys from Streamlit session state."""
    for filter_key, _, _, _ in FILTER_SPECS:
        widget_key = f"filter_{filter_key}"
        if widget_key in st.session_state:
            st.session_state[widget_key] = []
    st.session_state["active_filters"] = {}


def render_sidebar_filters(healthcare_data: Dict[str, pd.DataFrame]) -> Dict[str, List[Any]]:
    """Render dynamic multi-select filters in the sidebar and return selections."""
    selected: Dict[str, List[Any]] = {}

    if not isinstance(healthcare_data, dict) or not healthcare_data:
        return selected

    with st.sidebar.expander("Interactive Filters", expanded=False):
        st.button(
            "Reset Filters",
            key="reset_filters_btn",
            on_click=reset_all_filters,
            use_container_width=True,
        )

        for filter_key, label, sheet_key, col_name in FILTER_SPECS:
            df = healthcare_data.get(sheet_key)
            options = _get_unique_options(df, col_name)
            if not options:
                continue

            # Limit diagnosis dropdown height cleanly; multiselect handles search natively
            chosen = st.multiselect(
                label,
                options=options,
                key=f"filter_{filter_key}",
            )
            if chosen:
                selected[filter_key] = chosen

    st.session_state["active_filters"] = selected
    return selected


def apply_filters(
    healthcare_data: Dict[str, pd.DataFrame],
    selected_filters: Dict[str, List[Any]],
) -> Dict[str, pd.DataFrame]:
    """Apply active filters only to the DataFrames that contain the filtered fields."""
    if not isinstance(healthcare_data, dict):
        return {}

    if not selected_filters:
        return {k: df.copy() for k, df in healthcare_data.items()}

    filtered = {k: df.copy() for k, df in healthcare_data.items()}
    spec_map = {f_key: (s_key, col_name) for f_key, _, s_key, col_name in FILTER_SPECS}

    for filter_key, values in selected_filters.items():
        if not values or filter_key not in spec_map:
            continue

        sheet_key, col_name = spec_map[filter_key]
        df = filtered.get(sheet_key)
        if df is None or df.empty or col_name not in df.columns:
            continue

        # Compare safely while preserving numeric types (e.g. Visit Year / Visit Month)
        if pd.api.types.is_numeric_dtype(df[col_name]):
            filtered[sheet_key] = df[df[col_name].isin(values)].copy()
        else:
            str_vals = {str(v) for v in values}
            filtered[sheet_key] = df[df[col_name].astype(str).isin(str_vals)].copy()

    return filtered


def render_filtered_counts_bar(
    raw_data: Dict[str, pd.DataFrame],
    filtered_data: Dict[str, pd.DataFrame],
    active_filters: Dict[str, List[Any]],
) -> None:
    """Display a compact summary of filtered record counts when filters are active."""
    if not active_filters:
        return

    parts = []
    for key, label in [
        ("patient", "Patients"),
        ("visit", "Visits"),
        ("doctor", "Doctors"),
        ("treatment", "Treatments"),
        ("lab_test", "Lab Tests"),
        ("billing", "Bills"),
    ]:
        if key in raw_data and key in filtered_data:
            parts.append(f"{label}: {len(filtered_data[key]):,}/{len(raw_data[key]):,}")

    if parts:
        st.info(f"Active Filters Applied — " + " | ".join(parts))
