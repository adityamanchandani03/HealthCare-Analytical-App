"""
Admin Platform Analytics page for the Healthcare Data Analytics Platform.

Summarizes dataset upload trends, frequent dataset names, upload success vs
failure rates, user activity trends, and recent administrative audit logs.
"""

import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.role_manager import require_admin
from database.mongodb import get_collection
from visualizations import charts


def render_platform_analytics() -> None:
    """Render the Admin Platform Analytics page."""
    if not require_admin():
        return

    st.header("Platform Usage Analytics")
    st.caption("High-level operational insights across uploads, user activity, and admin audit logs.")

    try:
        uploads_col = get_collection(config.COLLECTION_DATASET_UPLOADS)
        login_col = get_collection(config.COLLECTION_LOGIN_LOGS)
        users_col = get_collection(config.COLLECTION_USERS)
        admin_logs_col = get_collection(config.COLLECTION_ADMIN_LOGS)

        uploads = list(uploads_col.find({}).sort("uploaded_at", DESCENDING).limit(2000))
        logins = list(login_col.find({"event_type": "login_success"}).sort("timestamp", DESCENDING).limit(2000))
        regs = list(users_col.find({}, {"created_at": 1}).sort("created_at", DESCENDING).limit(2000))
        audit_logs = list(admin_logs_col.find({}).sort("timestamp", DESCENDING).limit(50))
    except (PyMongoError, ValueError):
        st.error("Unable to load platform analytics from MongoDB.")
        return

    # 1. Upload Success vs Failure Metrics
    total_uploads = len(uploads)
    success_uploads = sum(1 for u in uploads if u.get("upload_status") == "success")
    failed_uploads = sum(1 for u in uploads if u.get("upload_status") == "failed")
    success_rate = round((success_uploads / total_uploads) * 100.0, 1) if total_uploads > 0 else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Uploads", f"{total_uploads:,}")
    c2.metric("Successful Uploads", f"{success_uploads:,}")
    c3.metric("Failed Uploads", f"{failed_uploads:,}")
    c4.metric("Upload Success Rate", f"{success_rate}%")

    col_a, col_b = st.columns(2)
    with col_a:
        if uploads:
            up_df = pd.DataFrame(uploads)
            up_df["uploaded_at"] = pd.to_datetime(up_df["uploaded_at"], errors="coerce", utc=True)
            valid_up = up_df.dropna(subset=["uploaded_at"]).copy()
            if not valid_up.empty:
                valid_up["Day"] = valid_up["uploaded_at"].dt.strftime("%Y-%m-%d")
                daily_up = valid_up.groupby("Day").size().reset_index(name="Uploads").sort_values("Day")
                charts.render_chart_or_empty(
                    charts.create_line_chart(daily_up, "Day", "Uploads", "Dataset Upload Trends")
                )
        else:
            st.info("No upload trends to display yet.")

    with col_b:
        if total_uploads > 0:
            rate_df = pd.DataFrame(
                [
                    {"Status": "Success", "Count": success_uploads},
                    {"Status": "Failed", "Count": failed_uploads},
                ]
            )
            charts.render_chart_or_empty(
                charts.create_pie_chart(rate_df, "Status", "Count", "Upload Success vs Failure Rate", hole=0.45)
            )
        else:
            st.info("No uploads recorded yet.")

    col_c, col_d = st.columns(2)
    with col_c:
        if uploads:
            name_counts = (
                pd.DataFrame(uploads)["dataset_name"]
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )
            name_counts.columns = ["Dataset Name", "Uploads"]
            charts.render_chart_or_empty(
                charts.create_bar_chart(
                    name_counts,
                    "Dataset Name",
                    "Uploads",
                    "Most Frequently Uploaded Datasets",
                    horizontal=True,
                )
            )
        else:
            st.info("No dataset names recorded yet.")

    with col_d:
        # Combined daily logins + registrations trend
        trend_frames = []
        if logins:
            l_df = pd.DataFrame(logins)
            l_df["Day"] = pd.to_datetime(l_df["timestamp"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
            l_daily = l_df.dropna(subset=["Day"]).groupby("Day").size().reset_index(name="Count")
            l_daily["Metric"] = "Successful Logins"
            trend_frames.append(l_daily)
        if regs:
            r_df = pd.DataFrame(regs)
            r_df["Day"] = pd.to_datetime(r_df["created_at"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
            r_daily = r_df.dropna(subset=["Day"]).groupby("Day").size().reset_index(name="Count")
            r_daily["Metric"] = "New Registrations"
            trend_frames.append(r_daily)

        if trend_frames:
            combined_trend = pd.concat(trend_frames, ignore_index=True).sort_values("Day")
            charts.render_chart_or_empty(
                charts.create_line_chart(
                    combined_trend,
                    "Day",
                    "Count",
                    "User Activity & Registration Trends",
                    color="Metric",
                )
            )
        else:
            st.info("No user activity trends recorded yet.")

    st.divider()
    st.subheader("Recent Administrative Audit Logs (`admin_logs`)")
    if audit_logs:
        audit_rows = []
        for a in audit_logs:
            ts = a.get("timestamp")
            audit_rows.append(
                {
                    "Timestamp": ts.strftime("%Y-%m-%d %H:%M:%S UTC") if ts else "—",
                    "Admin ID": str(a.get("admin_id", "—")),
                    "Action": a.get("action", "—"),
                    "Target User ID": str(a.get("target_user_id", "—")),
                    "Details": str(a.get("details", {})),
                }
            )
        st.dataframe(audit_rows, use_container_width=True, hide_index=True)
    else:
        st.info("No administrative actions logged yet.")
