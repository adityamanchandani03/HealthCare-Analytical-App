"""
Admin User Management page for the Healthcare Data Analytics Platform.

Allows verified administrators to search/filter users, inspect account
details, activate/deactivate accounts, and manage roles—while enforcing
self-lockout protection, last-active-admin protection, and audit logging.
Never displays passwords or password hashes.
"""

from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.auth_utils import get_current_user
from authentication.role_manager import require_admin
from database.activity_logger import log_admin_action, to_object_id
from database.mongodb import get_collection


def _count_active_admins(users_col) -> int:
    """Return the number of currently active administrator accounts."""
    return int(users_col.count_documents({"role": "admin", "account_status": "active"}))


def update_user_status(
    admin_id: str,
    target_user_id: str,
    new_status: str,
) -> Tuple[bool, str]:
    """Activate or deactivate a user account with strict admin safeguards."""
    if new_status not in ("active", "inactive", "suspended"):
        return False, "Invalid account status requested."

    if str(admin_id) == str(target_user_id) and new_status != "active":
        return False, "You cannot deactivate or suspend your own currently logged-in admin account."

    target_oid = to_object_id(target_user_id)
    if target_oid is None:
        return False, "Invalid target user ID."

    try:
        users_col = get_collection(config.COLLECTION_USERS)
        target_doc = users_col.find_one({"_id": target_oid}, {"password_hash": 0})
        if target_doc is None:
            return False, "Target user not found."

        prev_status = target_doc.get("account_status", "active")
        if prev_status == new_status:
            return True, f"User is already '{new_status}'."

        # Protect the last active administrator from deactivation
        if (
            target_doc.get("role") == "admin"
            and prev_status == "active"
            and new_status != "active"
            and _count_active_admins(users_col) <= 1
        ):
            return False, "Action blocked: cannot deactivate the last active administrator."

        users_col.update_one({"_id": target_oid}, {"$set": {"account_status": new_status}})
        action_name = "activate_user" if new_status == "active" else "deactivate_user"
        log_admin_action(
            admin_id=admin_id,
            action=action_name,
            target_user_id=target_oid,
            details={"previous_status": prev_status, "new_status": new_status},
        )
        return True, f"Updated account status for '{target_doc.get('email')}' to '{new_status}'."
    except (PyMongoError, ValueError):
        return False, "Database error while updating user status."


def update_user_role(
    admin_id: str,
    target_user_id: str,
    new_role: str,
) -> Tuple[bool, str]:
    """Change a user's role (`user` <-> `admin`) with last-admin protection."""
    if new_role not in ("user", "admin"):
        return False, "Invalid role requested."

    if str(admin_id) == str(target_user_id) and new_role != "admin":
        return False, "You cannot demote your own currently logged-in admin account."

    target_oid = to_object_id(target_user_id)
    if target_oid is None:
        return False, "Invalid target user ID."

    try:
        users_col = get_collection(config.COLLECTION_USERS)
        target_doc = users_col.find_one({"_id": target_oid}, {"password_hash": 0})
        if target_doc is None:
            return False, "Target user not found."

        prev_role = target_doc.get("role", "user")
        if prev_role == new_role:
            return True, f"User already has role '{new_role}'."

        if (
            prev_role == "admin"
            and target_doc.get("account_status") == "active"
            and new_role != "admin"
            and _count_active_admins(users_col) <= 1
        ):
            return False, "Action blocked: cannot demote the last active administrator."

        users_col.update_one({"_id": target_oid}, {"$set": {"role": new_role}})
        log_admin_action(
            admin_id=admin_id,
            action="change_role",
            target_user_id=target_oid,
            details={"previous_role": prev_role, "new_role": new_role},
        )
        return True, f"Updated role for '{target_doc.get('email')}' to '{new_role}'."
    except (PyMongoError, ValueError):
        return False, "Database error while updating user role."


def fetch_users_with_stats() -> List[Dict[str, Any]]:
    """Fetch all user accounts (without password_hash) enriched with login/upload counts."""
    users_col = get_collection(config.COLLECTION_USERS)
    login_col = get_collection(config.COLLECTION_LOGIN_LOGS)
    uploads_col = get_collection(config.COLLECTION_DATASET_UPLOADS)

    # Aggregate successful login counts per user_id
    login_counts = {
        str(doc["_id"]): int(doc["count"])
        for doc in login_col.aggregate(
            [
                {"$match": {"event_type": "login_success", "user_id": {"$ne": None}}},
                {"$group": {"_id": "$user_id", "count": {"$sum": 1}}},
            ]
        )
    }

    # Aggregate dataset upload counts per user_id
    upload_counts = {
        str(doc["_id"]): int(doc["count"])
        for doc in uploads_col.aggregate(
            [
                {"$group": {"_id": "$user_id", "count": {"$sum": 1}}},
            ]
        )
    }

    users = list(users_col.find({}, {"password_hash": 0}).sort("created_at", DESCENDING))
    enriched: List[Dict[str, Any]] = []
    for u in users:
        uid = str(u["_id"])
        created_at = u.get("created_at")
        last_login = u.get("last_login")
        enriched.append(
            {
                "user_id": uid,
                "Full Name": u.get("full_name", "—"),
                "Email": u.get("email", "—"),
                "Registration Date": created_at.strftime("%Y-%m-%d %H:%M UTC") if created_at else "—",
                "created_date_raw": created_at.date() if created_at else None,
                "Last Login": last_login.strftime("%Y-%m-%d %H:%M UTC") if last_login else "Never",
                "Total Login Count": login_counts.get(uid, 0),
                "Total Dataset Uploads": upload_counts.get(uid, 0),
                "Role": u.get("role", "user"),
                "Account Status": u.get("account_status", "active"),
            }
        )
    return enriched


def render_user_management() -> None:
    """Render the Admin User Management page."""
    if not require_admin():
        return

    current_admin = get_current_user()
    if current_admin is None:
        return

    st.header("User Management")
    st.caption("Search, inspect, activate/deactivate accounts, and manage roles with full audit logging.")

    try:
        all_users = fetch_users_with_stats()
    except (PyMongoError, ValueError):
        st.error("Unable to load user accounts from MongoDB.")
        return

    if not all_users:
        st.info("No registered users found.")
        return

    # Search & Filter Controls
    c1, c2, c3, c4 = st.columns(4)
    name_query = c1.text_input("Search by Name", placeholder="e.g., Priya").strip().lower()
    email_query = c2.text_input("Search by Email", placeholder="e.g., @example.com").strip().lower()
    role_filter = c3.selectbox("Filter by Role", options=["All", "user", "admin"])
    status_filter = c4.selectbox("Filter by Status", options=["All", "active", "inactive", "suspended"])

    valid_dates = [u["created_date_raw"] for u in all_users if u["created_date_raw"] is not None]
    date_range = None
    if valid_dates:
        min_d, max_d = min(valid_dates), max(valid_dates)
        date_range = st.date_input(
            "Filter by Registration Date Range",
            value=(min_d, max_d),
            min_value=min_d,
            max_value=max_d,
        )

    filtered = []
    for u in all_users:
        if name_query and name_query not in u["Full Name"].lower():
            continue
        if email_query and email_query not in u["Email"].lower():
            continue
        if role_filter != "All" and u["Role"] != role_filter:
            continue
        if status_filter != "All" and u["Account Status"] != status_filter:
            continue
        if (
            isinstance(date_range, tuple)
            and len(date_range) == 2
            and u["created_date_raw"] is not None
        ):
            if not (date_range[0] <= u["created_date_raw"] <= date_range[1]):
                continue
        filtered.append(u)

    display_cols = [
        "Full Name",
        "Email",
        "Registration Date",
        "Last Login",
        "Total Login Count",
        "Total Dataset Uploads",
        "Role",
        "Account Status",
    ]
    st.dataframe(
        pd.DataFrame(filtered)[display_cols] if filtered else pd.DataFrame(columns=display_cols),
        use_container_width=True,
        hide_index=True,
    )

    if not filtered:
        st.info("No users match the selected filters.")
        return

    st.divider()
    st.subheader("Account Details & Administrative Actions")

    user_options = {f"{u['Full Name']} ({u['Email']})": u for u in filtered}
    selected_label = st.selectbox("Select User", options=list(user_options.keys()))
    selected_user = user_options[selected_label]

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Role", selected_user["Role"])
    d2.metric("Status", selected_user["Account Status"])
    d3.metric("Successful Logins", selected_user["Total Login Count"])
    d4.metric("Dataset Uploads", selected_user["Total Dataset Uploads"])

    act_col1, act_col2 = st.columns(2)

    with act_col1:
        st.markdown("**Account Status Control**")
        b1, b2 = st.columns(2)
        if b1.button("Activate User", key="activate_user_btn", use_container_width=True):
            if require_admin():
                ok, msg = update_user_status(current_admin["user_id"], selected_user["user_id"], "active")
                st.success(msg) if ok else st.error(msg)
                if ok:
                    st.rerun()

        if b2.button("Deactivate User", key="deactivate_user_btn", use_container_width=True):
            if require_admin():
                ok, msg = update_user_status(current_admin["user_id"], selected_user["user_id"], "inactive")
                st.success(msg) if ok else st.error(msg)
                if ok:
                    st.rerun()

    with act_col2:
        st.markdown("**Protected Role Management**")
        target_role = st.selectbox(
            "Assign Role",
            options=["user", "admin"],
            index=0 if selected_user["Role"] == "user" else 1,
            key="assign_role_select",
        )
        if st.button("Update Role", key="update_role_btn", use_container_width=True):
            if require_admin():
                ok, msg = update_user_role(current_admin["user_id"], selected_user["user_id"], target_role)
                st.success(msg) if ok else st.error(msg)
                if ok:
                    st.rerun()
