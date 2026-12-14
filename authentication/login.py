"""
User login logic and Streamlit form for the Healthcare Data Analytics Platform.

Verifies credentials against MongoDB using bcrypt, checks account status,
updates `last_login`, records login events in `login_logs`, and initializes
the authenticated session state.
"""

from typing import Any, Dict, Optional, Tuple
import streamlit as st
from pymongo.errors import PyMongoError

import config
from authentication.auth_utils import (
    normalize_email,
    set_authenticated_session,
    validate_email,
    verify_password,
)
from database.activity_logger import log_login_event, utc_now
from database.mongodb import get_collection


def authenticate_user(
    email: str,
    password: str,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Verify email and password against MongoDB and return safe outcome.

    Returns:
        Tuple[bool, str, Optional[dict]]:
            (True, message, user_doc) on success,
            (False, safe_error_message, None) on failure.
    """
    ok, msg = validate_email(email)
    if not ok:
        return False, msg, None

    if not password:
        return False, "Password is required.", None

    normalized_email = normalize_email(email)

    try:
        users_col = get_collection(config.COLLECTION_USERS)
        user_doc = users_col.find_one({"email": normalized_email})

        if user_doc is None:
            log_login_event(None, normalized_email, "login_failed")
            return False, "Invalid email or password.", None

        if not verify_password(password, user_doc.get("password_hash", "")):
            log_login_event(user_doc["_id"], normalized_email, "login_failed")
            return False, "Invalid email or password.", None

        if user_doc.get("account_status") != "active":
            log_login_event(user_doc["_id"], normalized_email, "login_failed")
            return (
                False,
                "Your account is inactive or suspended. Please contact an administrator.",
                None,
            )

        # Update last_login timestamp and log successful login
        users_col.update_one(
            {"_id": user_doc["_id"]},
            {"$set": {"last_login": utc_now()}},
        )
        log_login_event(user_doc["_id"], normalized_email, "login_success")

        return True, "Login successful.", user_doc
    except ValueError as exc:
        return False, str(exc), None
    except PyMongoError:
        return False, "Unable to sign in right now due to a database connection error.", None


def render_login_form() -> None:
    """Render the Streamlit login form and initialize session on success."""
    st.subheader("Sign In to Your Account")

    with st.form("login_form", clear_on_submit=False):
        email = st.text_input("Email Address", placeholder="name@example.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

    if submitted:
        success, message, user_doc = authenticate_user(email, password)
        if success and user_doc is not None:
            set_authenticated_session(user_doc)
            st.success(message)
            st.rerun()
        else:
            st.error(message)
