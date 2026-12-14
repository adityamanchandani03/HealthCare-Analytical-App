"""
Authentication utilities for validation, bcrypt password hashing, and session handling.

Keeps password hashing, input validation rules, and Streamlit session cleanup
in one reusable module so registration, login, logout, and admin setup stay
consistent.
"""

import re
from typing import Any, Dict, Optional, Tuple
import bcrypt
import streamlit as st

# Standard email format check (local@domain.tld)
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

# Session keys cleared completely on logout so no user data leaks across sessions
SESSION_KEYS_TO_CLEAR = (
    "authenticated",
    "user",
    "healthcare_data",
    "filtered_data",
    "active_filters",
    "dataset_name",
    "upload_summary",
    "validation_report",
    "current_user_page",
    "current_admin_page",
    "prepared_pdf_bytes",
    "prepared_excel_bytes",
)


def normalize_email(email: str) -> str:
    """Strip surrounding whitespace and convert email to lowercase."""
    return (email or "").strip().lower()


def validate_full_name(full_name: str) -> Tuple[bool, str]:
    """Validate that the user's full name is present and reasonable in length."""
    cleaned = (full_name or "").strip()
    if len(cleaned) < 2:
        return False, "Full Name must be at least 2 characters long."
    if len(cleaned) > 100:
        return False, "Full Name must be 100 characters or fewer."
    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """Validate email presence and format."""
    normalized = normalize_email(email)
    if not normalized:
        return False, "Email address is required."
    if not EMAIL_REGEX.match(normalized):
        return False, "Please enter a valid email address (for example: name@example.com)."
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """Enforce strong password rules compatible with bcrypt's 72-byte limit."""
    if not password:
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password.encode("utf-8")) > 72:
        return False, "Password must not exceed 72 bytes."
    if not any(ch.isupper() for ch in password):
        return False, "Password must include at least one uppercase letter."
    if not any(ch.islower() for ch in password):
        return False, "Password must include at least one lowercase letter."
    if not any(ch.isdigit() for ch in password):
        return False, "Password must include at least one number."
    if not any(not ch.isalnum() for ch in password):
        return False, "Password must include at least one special character (e.g., !@#$%)."
    return True, ""


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt with a random salt."""
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def build_safe_user_session(user_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Extract only safe non-sensitive fields for Streamlit session state.

    Never stores password_hash in session state.
    """
    return {
        "user_id": str(user_doc["_id"]),
        "full_name": user_doc.get("full_name", ""),
        "email": user_doc.get("email", ""),
        "role": user_doc.get("role", "user"),
        "account_status": user_doc.get("account_status", "active"),
    }


def set_authenticated_session(user_doc: Dict[str, Any]) -> None:
    """Initialize authenticated Streamlit session state for a verified user."""
    st.session_state["authenticated"] = True
    st.session_state["user"] = build_safe_user_session(user_doc)


def is_authenticated() -> bool:
    """Return True if the current Streamlit session has a verified user."""
    return (
        st.session_state.get("authenticated") is True
        and isinstance(st.session_state.get("user"), dict)
        and bool(st.session_state["user"].get("user_id"))
    )


def get_current_user() -> Optional[Dict[str, Any]]:
    """Return the safe user dictionary from session state, or None."""
    if not is_authenticated():
        return None
    return st.session_state.get("user")


def clear_user_session() -> None:
    """Remove authentication details, healthcare DataFrames, and filters from session."""
    for key in SESSION_KEYS_TO_CLEAR:
        if key in st.session_state:
            del st.session_state[key]
