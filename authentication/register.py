"""
User registration logic and Streamlit form for the Healthcare Data Analytics Platform.

Public registration always assigns `role = "user"` and `account_status = "active"`.
Passwords are hashed with bcrypt and never stored in plaintext.
"""

from typing import Tuple
import streamlit as st
from pymongo.errors import DuplicateKeyError, PyMongoError

import config
from authentication.auth_utils import (
    hash_password,
    normalize_email,
    validate_email,
    validate_full_name,
    validate_password,
)
from database.activity_logger import utc_now
from database.mongodb import get_collection


def register_user(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> Tuple[bool, str]:
    """Validate inputs and create a standard user account in MongoDB.

    Returns:
        Tuple[bool, str]: (True, success_message) or (False, error_message).
    """
    ok, msg = validate_full_name(full_name)
    if not ok:
        return False, msg

    ok, msg = validate_email(email)
    if not ok:
        return False, msg

    ok, msg = validate_password(password)
    if not ok:
        return False, msg

    if password != confirm_password:
        return False, "Passwords do not match. Please re-enter them carefully."

    normalized_email = normalize_email(email)
    cleaned_name = full_name.strip()

    try:
        users_col = get_collection(config.COLLECTION_USERS)

        # Check explicitly if email is already registered
        if users_col.find_one({"email": normalized_email}, {"_id": 1}) is not None:
            return False, "An account with this email address already exists."

        user_document = {
            "full_name": cleaned_name,
            "email": normalized_email,
            "password_hash": hash_password(password),
            # Public registration is strictly restricted to standard users
            "role": "user",
            "account_status": "active",
            "created_at": utc_now(),
            "last_login": None,
        }

        users_col.insert_one(user_document)
        return True, "Registration successful! You can now log in using your email and password."
    except DuplicateKeyError:
        return False, "An account with this email address already exists."
    except ValueError as exc:
        return False, str(exc)
    except PyMongoError:
        return False, "Unable to complete registration right now due to a database error."


def render_register_form() -> None:
    """Render the Streamlit user registration form."""
    st.subheader("Create a New Account")
    st.caption(
        "Password must be at least 8 characters and include uppercase, "
        "lowercase, a number, and a special character."
    )

    with st.form("register_form", clear_on_submit=False):
        full_name = st.text_input("Full Name", placeholder="e.g., Priya Patel")
        email = st.text_input("Email Address", placeholder="e.g., priya@example.com")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")

        submitted = st.form_submit_button("Register", type="primary", use_container_width=True)

    if submitted:
        success, message = register_user(full_name, email, password, confirm_password)
        if success:
            st.success(message)
        else:
            st.error(message)
