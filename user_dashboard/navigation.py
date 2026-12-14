"""
User Dashboard navigation and page routing for the Healthcare Data Analytics Platform.

Enforces `require_user()` before rendering any user dashboard page, renders
an interactive grouped sidebar navigation menu, dynamic filters when a dataset
is loaded, and routes to Overview, Upload, all 8 Analytics views, Customize
Charts, Download Reports, and My Upload History.
"""

import html
import streamlit as st

import config
from authentication.auth_utils import get_current_user
from authentication.logout import render_logout_button
from authentication.role_manager import require_user
from user_dashboard.analysis_pages import (
    render_billing_page,
    render_combined_page,
    render_diagnosis_page,
    render_doctor_page,
    render_lab_page,
    render_patient_page,
    render_treatment_page,
    render_visit_page,
)
from user_dashboard.customization import render_customization_page
from user_dashboard.filters import (
    apply_filters,
    render_filtered_counts_bar,
    render_sidebar_filters,
)
from user_dashboard.overview import render_user_overview
from user_dashboard.reports_page import render_reports_page
from user_dashboard.upload import render_upload_history_page, render_upload_page

USER_NAV_SECTIONS = [
    (
        "Core",
        [
            ("Overview", "📊"),
            ("Upload Dataset", "📤"),
            ("My Upload History", "🕒"),
        ],
    ),
    (
        "Healthcare Analytics",
        [
            ("Patient Demographics", "👥"),
            ("Visit Analysis", "🏥"),
            ("Doctor Analysis", "👨‍⚕️"),
            ("Diagnosis Analysis", "🩺"),
            ("Treatment Analysis", "💊"),
            ("Lab Test Analysis", "🧪"),
            ("Billing Analysis", "💳"),
            ("Combined Insights", "🔗"),
        ],
    ),
    (
        "Tools & Exports",
        [
            ("Customize Charts", "🎨"),
            ("Download Reports", "📄"),
        ],
    ),
]


def _get_initials(full_name: str) -> str:
    """Return 1-2 uppercase initials from a user's full name."""
    parts = [p for p in (full_name or "").strip().split() if p]
    if not parts:
        return "U"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _render_profile_card(full_name: str, email: str, role: str) -> None:
    """Render a compact profile card in the sidebar."""
    initials = html.escape(_get_initials(full_name))
    safe_name = html.escape(full_name or "User")
    safe_email = html.escape(email or "")
    safe_role = html.escape(role or "user")

    st.markdown(
        f"""
        <div class="sidebar-profile-card">
            <div class="sidebar-avatar">{initials}</div>
            <div class="sidebar-profile-meta">
                <div class="sidebar-profile-name">{safe_name}</div>
                <div class="sidebar-profile-email">{safe_email}</div>
                <span class="sidebar-role-pill">{safe_role}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_user_dashboard() -> None:
    """Render the User Dashboard sidebar, interactive filters, and active page."""
    if not require_user():
        return

    user = get_current_user()
    if user is None:
        return

    if "current_user_page" not in st.session_state:
        st.session_state["current_user_page"] = "Overview"

    selected_page = st.session_state["current_user_page"]
    raw_data = st.session_state.get("healthcare_data")
    has_data = isinstance(raw_data, dict) and bool(raw_data)

    with st.sidebar:
        st.markdown(f"### {config.APP_ICON} User Portal")
        _render_profile_card(user["full_name"], user["email"], user["role"])

        for section_title, items in USER_NAV_SECTIONS:
            st.markdown(f"<div class='nav-section-label'>{section_title}</div>", unsafe_allow_html=True)
            for page_name, icon in items:
                is_active = selected_page == page_name
                if st.button(
                    f"{icon}  {page_name}",
                    key=f"nav_user_{page_name}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["current_user_page"] = page_name
                    st.rerun()

        st.divider()
        if has_data:
            st.success(f"Dataset: {st.session_state.get('dataset_name', 'Loaded')}")
        else:
            st.caption("Dataset: None loaded in session")

    # Render dynamic sidebar filters only when a dataset is loaded
    active_filters = {}
    filtered_data = None
    if has_data:
        active_filters = render_sidebar_filters(raw_data)
        filtered_data = apply_filters(raw_data, active_filters)
        st.session_state["filtered_data"] = filtered_data

    with st.sidebar:
        render_logout_button(key="user_logout_btn")

    analytical_pages = {
        "Overview",
        "Patient Demographics",
        "Visit Analysis",
        "Doctor Analysis",
        "Diagnosis Analysis",
        "Treatment Analysis",
        "Lab Test Analysis",
        "Billing Analysis",
        "Combined Insights",
        "Customize Charts",
        "Download Reports",
    }
    if has_data and selected_page in analytical_pages:
        render_filtered_counts_bar(raw_data, filtered_data, active_filters)

    if selected_page == "Overview":
        render_user_overview(filtered_data)
    elif selected_page == "Upload Dataset":
        render_upload_page()
    elif selected_page == "My Upload History":
        render_upload_history_page()
    elif selected_page == "Patient Demographics":
        render_patient_page(filtered_data)
    elif selected_page == "Visit Analysis":
        render_visit_page(filtered_data)
    elif selected_page == "Doctor Analysis":
        render_doctor_page(filtered_data)
    elif selected_page == "Diagnosis Analysis":
        render_diagnosis_page(filtered_data)
    elif selected_page == "Treatment Analysis":
        render_treatment_page(filtered_data)
    elif selected_page == "Lab Test Analysis":
        render_lab_page(filtered_data)
    elif selected_page == "Billing Analysis":
        render_billing_page(filtered_data)
    elif selected_page == "Combined Insights":
        render_combined_page(filtered_data)
    elif selected_page == "Customize Charts":
        render_customization_page(filtered_data)
    elif selected_page == "Download Reports":
        render_reports_page(filtered_data, active_filters)
