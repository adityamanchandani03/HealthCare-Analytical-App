"""
Role-based access control (RBAC) manager for the Healthcare Data Analytics Platform.

Verifies the authenticated user's role and account status directly against
MongoDB rather than trusting client-side or session-only values. Every
protected dashboard and administrative operation calls these guards.
"""

from typing import Optional, Tuple
import streamlit as st
from pymongo.errors import PyMongoError

import config
from authentication.auth_utils import (
    clear_user_session,
    get_current_user,
    is_authenticated,
)
from database.activity_logger import to_object_id
from database.mongodb import get_collection


def fetch_verified_user_role(
    user_id: str,
) -> Tuple[bool, Optional[str], Optional[str]]:
    """Query MongoDB for the user's current role and account status.

    Returns:
        Tuple[bool, Optional[str], Optional[str]]:
            (is_active_and_valid, role, account_status)
    """
    oid = to_object_id(user_id)
    if oid is None:
        return False, None, None

    try:
        users_col = get_collection(config.COLLECTION_USERS)
        user_doc = users_col.find_one(
            {"_id": oid},
            {"role": 1, "account_status": 1},
        )
        if user_doc is None:
            return False, None, None

        role = user_doc.get("role")
        status = user_doc.get("account_status")
        if status != "active" or role not in ("user", "admin"):
            return False, role, status

        return True, role, status
    except (PyMongoError, ValueError):
        # Fail closed on database errors so unauthorized access is never granted
        return False, None, None


def get_verified_role() -> Optional[str]:
    """Return the MongoDB-verified role for the currently logged-in user.

    Also synchronizes `st.session_state['user']['role']` with the database
    truth so tampered session state cannot escalate privileges.
    """
    if not is_authenticated():
        return None

    user = get_current_user()
    if user is None:
        return None

    is_valid, db_role, db_status = fetch_verified_user_role(user.get("user_id", ""))
    if not is_valid or db_role is None:
        return None

    # Keep session state synchronized with verified database values
    st.session_state["user"]["role"] = db_role
    st.session_state["user"]["account_status"] = db_status
    return db_role


def require_role(allowed_roles: Tuple[str, ...]) -> bool:
    """Verify that the current user is authenticated, active, and has an allowed role.

    Displays a clear error message and returns False if access is denied.
    """
    if not is_authenticated():
        st.error("Authentication required. Please log in to continue.")
        return False

    verified_role = get_verified_role()
    if verified_role is None:
        clear_user_session()
        st.error("Your session is no longer valid or your account is inactive. Please log in again.")
        return False

    if verified_role not in allowed_roles:
        st.error("Access Denied: You do not have permission to access this section.")
        return False

    return True


def require_admin() -> bool:
    """Guard that allows access only to verified active administrators."""
    return require_role(("admin",))


def require_user() -> bool:
    """Guard that allows access only to verified active standard users."""
    return require_role(("user",))
