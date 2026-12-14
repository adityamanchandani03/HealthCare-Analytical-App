"""
Admin Dashboard Overview page for the Healthcare Data Analytics Platform.

Displays platform-level KPIs from MongoDB metadata collections (`users`,
`login_logs`, `dataset_uploads`). Strictly excludes private patient data.
"""

from datetime import timedelta
from typing import Dict
import streamlit as st
from pymongo.errors import PyMongoError

import config
from authentication.role_manager import require_admin
from database.activity_logger import utc_now
from database.mongodb import get_collection


def fetch_admin_overview_kpis() -> Dict[str, int]:
    """Compute platform-level KPI counts from MongoDB metadata collections."""
    users_col = get_collection(config.COLLECTION_USERS)
    login_col = get_collection(config.COLLECTION_LOGIN_LOGS)
    uploads_col = get_collection(config.COLLECTION_DATASET_UPLOADS)

    thirty_days_ago = utc_now() - timedelta(days=30)

    total_users = users_col.count_documents({})
    total_logins = login_col.count_documents({"event_type": "login_success"})

    # Active users = distinct users with at least one successful login in last 30 days
    active_user_ids = login_col.distinct(
        "user_id",
        {
            "event_type": "login_success",
            "timestamp": {"$gte": thirty_days_ago},
            "user_id": {"$ne": None},
        },
    )
    active_users_30d = len(active_user_ids)

    total_uploads = uploads_col.count_documents({})
    successful_uploads = uploads_col.count_documents({"upload_status": "success"})
    failed_uploads = uploads_col.count_documents({"upload_status": "failed"})

    return {
        "total_users": total_users,
        "active_users_30d": active_users_30d,
        "total_logins": total_logins,
        "total_uploads": total_uploads,
        "successful_uploads": successful_uploads,
        "failed_uploads": failed_uploads,
    }


def render_admin_overview() -> None:
    """Render the Admin Dashboard Overview page."""
    if not require_admin():
        return

    st.header("Admin Dashboard — Platform Overview")
    st.caption(
        "Active Users are defined as accounts with at least one successful login "
        "within the last 30 days. Admins monitor platform metadata only; private "
        "patient records are never accessible here."
    )

    try:
        kpis = fetch_admin_overview_kpis()
    except (PyMongoError, ValueError):
        st.error("Unable to load platform KPIs from MongoDB right now.")
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Registered Users", f"{kpis['total_users']:,}")
    col2.metric("Active Users (30d)", f"{kpis['active_users_30d']:,}")
    col3.metric("Total Successful Logins", f"{kpis['total_logins']:,}")

    col4, col5, col6 = st.columns(3)
    col4.metric("Total Dataset Uploads", f"{kpis['total_uploads']:,}")
    col5.metric("Successful Uploads", f"{kpis['successful_uploads']:,}")
    col6.metric("Failed Uploads", f"{kpis['failed_uploads']:,}")
