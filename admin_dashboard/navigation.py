"""
Admin Dashboard navigation and page routing for the Healthcare Data Analytics Platform.

Verifies `require_admin()` before rendering any administrative view or action,
and provides an interactive grouped sidebar navigation menu.
"""

import html
import streamlit as st

import config
from admin_dashboard.login_analytics import render_login_analytics
from admin_dashboard.overview import render_admin_overview
from admin_dashboard.platform_analytics import render_platform_analytics
from admin_dashboard.registration_analytics import render_registration_analytics
from admin_dashboard.upload_monitoring import render_upload_monitoring
from admin_dashboard.user_management import render_user_management
from authentication.auth_utils import get_current_user
from authentication.logout import render_logout_button
from authentication.role_manager import require_admin

ADMIN_NAV_SECTIONS = [
    (
        "Overview",
        [
            ("Admin Overview", "📊"),
        ],
    ),
    (
        "Governance & Monitoring",
        [
            ("User Management", "👥"),
            ("Registration Analytics", "📝"),
            ("Login Activity Analytics", "🔐"),
            ("Dataset Upload Monitoring", "📂"),
            ("Platform Analytics", "📈"),
        ],
    ),
]


def _get_initials(full_name: str) -> str:
    """Return 1-2 uppercase initials from an admin's full name."""
    parts = [p for p in (full_name or "").strip().split() if p]
    if not parts:
        return "A"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _render_admin_profile_card(full_name: str, email: str, role: str) -> None:
    """Render a compact admin profile card in the sidebar."""
    initials = html.escape(_get_initials(full_name))
    safe_name = html.escape(full_name or "Admin")
    safe_email = html.escape(email or "")
    safe_role = html.escape(role or "admin")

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


def render_admin_dashboard() -> None:
    """Render the Admin Dashboard sidebar and active page."""
    if not require_admin():
        return

    user = get_current_user()
    if user is None:
        return

    if "current_admin_page" not in st.session_state:
        st.session_state["current_admin_page"] = "Admin Overview"

    selected_page = st.session_state["current_admin_page"]

    with st.sidebar:
        st.markdown(f"### {config.APP_ICON} Admin Portal")
        _render_admin_profile_card(user["full_name"], user["email"], user["role"])

        for section_title, items in ADMIN_NAV_SECTIONS:
            st.markdown(f"<div class='nav-section-label'>{section_title}</div>", unsafe_allow_html=True)
            for page_name, icon in items:
                is_active = selected_page == page_name
                if st.button(
                    f"{icon}  {page_name}",
                    key=f"nav_admin_{page_name}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["current_admin_page"] = page_name
                    st.rerun()

        st.divider()
        st.caption("Privacy Mode: Patient records are never stored in MongoDB or exposed to admins.")
        render_logout_button(key="admin_logout_btn")

    if selected_page == "Admin Overview":
        render_admin_overview()
    elif selected_page == "User Management":
        render_user_management()
    elif selected_page == "Registration Analytics":
        render_registration_analytics()
    elif selected_page == "Login Activity Analytics":
        render_login_analytics()
    elif selected_page == "Dataset Upload Monitoring":
        render_upload_monitoring()
    elif selected_page == "Platform Analytics":
        render_platform_analytics()
