"""
Admin Login Activity Analytics page for the Healthcare Data Analytics Platform.

Displays successful logins, failed login attempts, logout events, activity
trends over time, most active users, and recent authentication events.
"""

import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.role_manager import require_admin
from database.mongodb import get_collection
from visualizations import charts


def render_login_analytics() -> None:
    """Render the Admin Login Activity Analytics page."""
    if not require_admin():
        return

    st.header("Login Activity Analytics")
    st.caption("Monitors successful logins, failed attempts, logouts, and active users.")

    try:
        login_col = get_collection(config.COLLECTION_LOGIN_LOGS)
        events = list(login_col.find({}).sort("timestamp", DESCENDING).limit(2000))
    except (PyMongoError, ValueError):
        st.error("Unable to load login activity from MongoDB.")
        return

    if not events:
        st.info("No login or logout events recorded yet.")
        return

    df = pd.DataFrame(events)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)

    success_count = int((df["event_type"] == "login_success").sum())
    failed_count = int((df["event_type"] == "login_failed").sum())
    logout_count = int((df["event_type"] == "logout").sum())

    c1, c2, c3 = st.columns(3)
    c1.metric("Successful Logins", f"{success_count:,}")
    c2.metric("Failed Login Attempts", f"{failed_count:,}")
    c3.metric("Logout Events", f"{logout_count:,}")

    valid_ts = df.dropna(subset=["timestamp"]).copy()
    if not valid_ts.empty:
        valid_ts["Day"] = valid_ts["timestamp"].dt.strftime("%Y-%m-%d")
        daily_events = (
            valid_ts.groupby(["Day", "event_type"])
            .size()
            .reset_index(name="Count")
            .sort_values("Day")
        )
        charts.render_chart_or_empty(
            charts.create_line_chart(
                daily_events,
                "Day",
                "Count",
                "Authentication Activity Over Time",
                color="event_type",
            )
        )

    # Most active users (by successful logins)
    success_df = df[df["event_type"] == "login_success"]
    col_a, col_b = st.columns(2)
    with col_a:
        if not success_df.empty and "email" in success_df.columns:
            top_users = (
                success_df["email"]
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )
            top_users.columns = ["Email", "Successful Logins"]
            charts.render_chart_or_empty(
                charts.create_bar_chart(
                    top_users,
                    "Email",
                    "Successful Logins",
                    "Most Active Users (Top 10)",
                    horizontal=True,
                )
            )
        else:
            st.info("No successful logins recorded yet.")

    with col_b:
        event_dist = df["event_type"].value_counts().reset_index()
        event_dist.columns = ["Event Type", "Count"]
        charts.render_chart_or_empty(
            charts.create_pie_chart(
                event_dist,
                "Event Type",
                "Count",
                "Auth Event Breakdown",
                hole=0.45,
            )
        )

    st.subheader("Recent Login & Logout Events")
    display_df = df[[c for c in ["email", "event_type", "timestamp"] if c in df.columns]].head(30).copy()
    if "timestamp" in display_df.columns:
        display_df["timestamp"] = display_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    st.dataframe(display_df, use_container_width=True, hide_index=True)
