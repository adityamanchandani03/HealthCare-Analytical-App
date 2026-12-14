"""
Entry point for the Healthcare Data Analytics Platform.

Stage 4 wires MongoDB-verified role-based routing:
- Unauthenticated visitors -> Login / Register portal
- Verified `user` role -> User Dashboard
- Verified `admin` role -> Admin Dashboard
"""

import streamlit as st

import config
from admin_dashboard.navigation import render_admin_dashboard
from authentication.auth_utils import clear_user_session, is_authenticated
from authentication.login import render_login_form
from authentication.register import render_register_form
from authentication.role_manager import get_verified_role
from database.mongodb import check_connection
from user_dashboard.navigation import render_user_dashboard


def configure_page() -> None:
    """Configure Streamlit page metadata and default layout."""
    st.set_page_config(
        page_title=config.APP_NAME,
        page_icon=config.APP_ICON,
        layout="wide",
        initial_sidebar_state="expanded",
    )


def apply_base_styles() -> None:
    """Apply clean, consistent healthcare-themed styling to the app."""
    primary = config.THEME_COLORS["primary"]
    secondary = config.THEME_COLORS["secondary"]

    st.markdown(
        f"""
        <style>
            .hero-banner {{
                background: linear-gradient(135deg, {primary}, {secondary});
                padding: 1.5rem 2rem;
                border-radius: 12px;
                color: white;
                margin-bottom: 1.5rem;
            }}
            .hero-banner h1 {{
                margin: 0;
                font-size: 2rem;
                color: white;
            }}
            .hero-banner p {{
                margin: 0.4rem 0 0 0;
                opacity: 0.95;
                font-size: 1rem;
            }}
            .status-card {{
                background-color: #F8FAFC;
                border-left: 4px solid {primary};
                padding: 1rem 1.25rem;
                border-radius: 8px;
                margin-bottom: 1rem;
            }}
            /* Interactive Sidebar Profile Card & Nav Styling */
            .sidebar-profile-card {{
                display: flex;
                align-items: center;
                gap: 0.75rem;
                padding: 0.85rem 0.9rem;
                border-radius: 12px;
                background: linear-gradient(135deg, #F0FDFA, #EFF6FF);
                border: 1px solid #CCFBF1;
                margin-bottom: 0.85rem;
            }}
            .sidebar-avatar {{
                width: 38px;
                height: 38px;
                border-radius: 50%;
                background: linear-gradient(135deg, {primary}, {secondary});
                color: #FFFFFF;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 700;
                font-size: 0.95rem;
                flex-shrink: 0;
            }}
            .sidebar-profile-meta {{
                overflow: hidden;
            }}
            .sidebar-profile-name {{
                font-weight: 700;
                font-size: 0.95rem;
                color: #0F172A;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .sidebar-profile-email {{
                font-size: 0.76rem;
                color: #475569;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .sidebar-role-pill {{
                display: inline-block;
                margin-top: 0.25rem;
                padding: 0.1rem 0.5rem;
                border-radius: 999px;
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
                background-color: #CCFBF1;
                color: {primary};
            }}
            .nav-section-label {{
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                color: #64748B;
                margin: 0.75rem 0 0.35rem 0.2rem;
            }}
            [data-testid="stSidebar"] .stButton > button {{
                justify-content: flex-start;
                border-radius: 10px;
                padding: 0.45rem 0.75rem;
                font-size: 0.88rem;
                font-weight: 500;
                transition: all 0.18s ease;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
                background-color: transparent;
                border: 1px solid transparent;
                color: #1E293B;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
                background-color: #F0FDFA;
                border-color: #99F6E4;
                color: {primary};
                transform: translateX(3px);
            }}
            [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
                background: linear-gradient(135deg, {primary}, {secondary});
                border: none;
                color: #FFFFFF;
                font-weight: 600;
                box-shadow: 0 3px 10px rgba(15, 118, 110, 0.22);
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_auth_portal() -> None:
    """Render the Login and Registration portal for unauthenticated visitors."""
    with st.sidebar:
        st.title(f"{config.APP_ICON} {config.APP_NAME}")
        st.caption(f"Version `{config.APP_VERSION}`")
        ok, db_msg = check_connection()
        if ok:
            st.success("Database: Connected")
        else:
            st.warning(f"Database: {db_msg}")

        st.info(
            "Public registration creates standard **User** accounts only. "
            "Administrator accounts are provisioned via `authentication/admin_setup.py`."
        )

    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>{config.APP_ICON} {config.APP_NAME}</h1>
            <p>Secure Healthcare Analytics Portal — Sign in or register to continue</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        login_tab, register_tab = st.tabs(["Login", "Register"])
        with login_tab:
            render_login_form()
        with register_tab:
            render_register_form()

        st.caption(
            "Learning-version note: Authentication state is held in Streamlit "
            "`st.session_state` memory per browser session and does not provide "
            "enterprise-grade distributed session security."
        )


def main() -> None:
    """Run the Streamlit application with MongoDB-verified role routing."""
    configure_page()
    apply_base_styles()

    if not is_authenticated():
        render_auth_portal()
        return

    verified_role = get_verified_role()
    if verified_role == "admin":
        render_admin_dashboard()
    elif verified_role == "user":
        render_user_dashboard()
    else:
        clear_user_session()
        st.error("Your session could not be verified or your account is inactive. Please sign in again.")
        render_auth_portal()


if __name__ == "__main__":
    main()
