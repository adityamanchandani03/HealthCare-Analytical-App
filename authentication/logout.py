"""
Logout handler for the Healthcare Data Analytics Platform.

Records the logout event in `login_logs` and wipes all authenticated user
details, uploaded healthcare DataFrames, and private filters from session state.
"""

import streamlit as st

from authentication.auth_utils import clear_user_session, get_current_user
from database.activity_logger import log_login_event


def logout_user() -> None:
    """Log the user's logout activity and clear all session data."""
    current_user = get_current_user()
    if current_user is not None:
        log_login_event(
            user_id=current_user.get("user_id"),
            email=current_user.get("email", ""),
            event_type="logout",
        )
    clear_user_session()


def render_logout_button(key: str = "logout_btn") -> None:
    """Render a Logout button that clears the session and redirects to Login."""
    if st.button("Logout", key=key, use_container_width=True):
        logout_user()
        st.rerun()
