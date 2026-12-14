"""
Admin Registration Analytics page for the Healthcare Data Analytics Platform.

Displays total registrations, daily/weekly/monthly registration trends,
and recently registered users (excluding password hashes).
"""

import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.role_manager import require_admin
from database.mongodb import get_collection
from visualizations import charts


def render_registration_analytics() -> None:
    """Render the Admin Registration Analytics page."""
    if not require_admin():
        return

    st.header("Registration Analytics")
    st.caption("Tracks user signup volume and registration trends over time.")

    try:
        users_col = get_collection(config.COLLECTION_USERS)
        docs = list(
            users_col.find({}, {"password_hash": 0}).sort("created_at", DESCENDING)
        )
    except (PyMongoError, ValueError):
        st.error("Unable to load registration data from MongoDB.")
        return

    if not docs:
        st.info("No user registrations recorded yet.")
        return

    df = pd.DataFrame(docs)
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
    valid_df = df.dropna(subset=["created_at"]).copy()

    total_regs = len(df)
    standard_users = int((df.get("role") == "user").sum()) if "role" in df.columns else 0
    active_users = int((df.get("account_status") == "active").sum()) if "account_status" in df.columns else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Registrations", f"{total_regs:,}")
    c2.metric("Standard Users", f"{standard_users:,}")
    c3.metric("Active Accounts", f"{active_users:,}")

    if not valid_df.empty:
        valid_df["Day"] = valid_df["created_at"].dt.strftime("%Y-%m-%d")
        valid_df["Week"] = valid_df["created_at"].dt.to_period("W").astype(str)
        valid_df["Month"] = valid_df["created_at"].dt.strftime("%Y-%m")

        daily = valid_df.groupby("Day").size().reset_index(name="Registrations").sort_values("Day")
        weekly = valid_df.groupby("Week").size().reset_index(name="Registrations").sort_values("Week")
        monthly = valid_df.groupby("Month").size().reset_index(name="Registrations").sort_values("Month")

        col_a, col_b = st.columns(2)
        with col_a:
            charts.render_chart_or_empty(
                charts.create_bar_chart(daily, "Day", "Registrations", "Daily Registrations")
            )
        with col_b:
            charts.render_chart_or_empty(
                charts.create_bar_chart(weekly, "Week", "Registrations", "Weekly Registrations")
            )

        charts.render_chart_or_empty(
            charts.create_line_chart(monthly, "Month", "Registrations", "Monthly Registration Trend")
        )

    st.subheader("Recently Registered Users")
    recent_cols = [c for c in ["full_name", "email", "role", "account_status", "created_at"] if c in df.columns]
    recent_df = df[recent_cols].head(20).copy()
    if "created_at" in recent_df.columns:
        recent_df["created_at"] = recent_df["created_at"].dt.strftime("%Y-%m-%d %H:%M UTC")
    st.dataframe(recent_df, use_container_width=True, hide_index=True)
