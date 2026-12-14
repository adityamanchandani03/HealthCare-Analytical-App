"""
Admin Dataset Upload Monitoring page for the Healthcare Data Analytics Platform.

Displays dataset upload metadata and validation summaries across users without
exposing private medical records or offering access to uploaded Excel files.
"""

from typing import Any, Dict, List
import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.role_manager import require_admin
from database.mongodb import get_collection


def _format_size(num_bytes: int) -> str:
    """Format byte size into KB or MB."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def render_upload_monitoring() -> None:
    """Render the Admin Dataset Upload Monitoring page (metadata only)."""
    if not require_admin():
        return

    st.header("Dataset Upload Monitoring")
    st.caption(
        "Monitors dataset upload metadata and validation outcomes. "
        "Private medical records and uploaded files are never stored or exposed here."
    )

    try:
        uploads_col = get_collection(config.COLLECTION_DATASET_UPLOADS)
        users_col = get_collection(config.COLLECTION_USERS)

        uploads = list(uploads_col.find({}).sort("uploaded_at", DESCENDING).limit(1000))
        users_map = {
            str(u["_id"]): {
                "full_name": u.get("full_name", "Unknown"),
                "email": u.get("email", "Unknown"),
            }
            for u in users_col.find({}, {"full_name": 1, "email": 1})
        }
    except (PyMongoError, ValueError):
        st.error("Unable to load dataset upload metadata from MongoDB.")
        return

    if not uploads:
        st.info("No dataset uploads have been recorded yet.")
        return

    rows: List[Dict[str, Any]] = []
    for rec in uploads:
        uid = str(rec.get("user_id", ""))
        user_info = users_map.get(uid, {"full_name": "Unknown", "email": "Unknown"})
        uploaded_at = rec.get("uploaded_at")
        summary = rec.get("validation_summary") or {}
        if "error" in summary:
            summary_str = str(summary["error"])
        else:
            summary_str = (
                f"Errors: {summary.get('error_count', 0)}, "
                f"Warnings: {summary.get('warning_count', 0)}, "
                f"Rel. Warnings: {summary.get('relationship_warnings', 0)}"
            )

        rows.append(
            {
                "User Name": user_info["full_name"],
                "User Email": user_info["email"],
                "Dataset Name": rec.get("dataset_name", "—"),
                "Upload Date": uploaded_at.strftime("%Y-%m-%d %H:%M UTC") if uploaded_at else "—",
                "upload_date_raw": uploaded_at.date() if uploaded_at else None,
                "File Size": _format_size(int(rec.get("file_size", 0))),
                "Sheets": int(rec.get("sheet_count", 0)),
                "Total Records": int(rec.get("total_records", 0)),
                "Upload Status": str(rec.get("upload_status", "—")).lower(),
                "Validation Summary": summary_str,
            }
        )

    # Filter Controls
    c1, c2, c3, c4 = st.columns(4)
    user_filter = c1.text_input("Filter by User (Name or Email)").strip().lower()
    dataset_filter = c2.text_input("Filter by Dataset Name").strip().lower()
    status_filter = c3.selectbox("Filter by Status", options=["All", "success", "failed"])

    valid_dates = [r["upload_date_raw"] for r in rows if r["upload_date_raw"] is not None]
    date_range = None
    if valid_dates:
        min_d, max_d = min(valid_dates), max(valid_dates)
        date_range = c4.date_input(
            "Upload Date Range",
            value=(min_d, max_d),
            min_value=min_d,
            max_value=max_d,
        )

    filtered = []
    for r in rows:
        if user_filter and user_filter not in r["User Name"].lower() and user_filter not in r["User Email"].lower():
            continue
        if dataset_filter and dataset_filter not in r["Dataset Name"].lower():
            continue
        if status_filter != "All" and r["Upload Status"] != status_filter:
            continue
        if isinstance(date_range, tuple) and len(date_range) == 2 and r["upload_date_raw"] is not None:
            if not (date_range[0] <= r["upload_date_raw"] <= date_range[1]):
                continue
        filtered.append(r)

    display_cols = [
        "User Name",
        "User Email",
        "Dataset Name",
        "Upload Date",
        "File Size",
        "Sheets",
        "Total Records",
        "Upload Status",
        "Validation Summary",
    ]
    st.dataframe(
        pd.DataFrame(filtered)[display_cols] if filtered else pd.DataFrame(columns=display_cols),
        use_container_width=True,
        hide_index=True,
    )
