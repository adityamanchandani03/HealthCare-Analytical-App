"""
Dataset Upload and My Upload History pages for the User Dashboard.

Processes uploaded Excel workbooks through loader -> cleaner -> validator ->
relationship checker, stores cleaned DataFrames strictly in the user's
Streamlit session state, and logs metadata-only summaries to MongoDB.
"""

from typing import Any, Dict, List
import pandas as pd
import streamlit as st
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

import config
from authentication.auth_utils import get_current_user
from authentication.role_manager import require_user
from data_processing.data_cleaning import clean_all_sheets
from data_processing.excel_loader import load_excel_sheets, validate_file_metadata
from data_processing.relationships import validate_relationships
from data_processing.validation import validate_workbook
from database.activity_logger import log_dataset_upload, to_object_id
from database.mongodb import get_collection


def _format_file_size(num_bytes: int) -> str:
    """Format byte count into a human-readable KB or MB string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def render_upload_page() -> None:
    """Render the Excel Dataset Upload, Cleaning, and Validation page."""
    if not require_user():
        return

    user = get_current_user()
    if user is None:
        return

    st.header("Upload Healthcare Dataset")
    st.caption(
        f"Upload an Excel workbook ({', '.join(config.ALLOWED_EXCEL_EXTENSIONS)}, "
        f"max {config.MAX_UPLOAD_SIZE_MB} MB) containing the seven healthcare sheets. "
        "Your data stays in your private session memory and is never stored in MongoDB."
    )

    uploaded_file = st.file_uploader(
        "Choose a healthcare Excel file",
        type=["xlsx", "xls"],
        help="Expected sheets: Patient, Doctor, Visit, Treatment, Lab Test, Department, Billing.",
    )

    if uploaded_file is None:
        if st.session_state.get("healthcare_data"):
            st.success(
                f"Currently loaded in session: **{st.session_state.get('dataset_name')}**. "
                "Upload a new file above if you want to replace it."
            )
        return

    file_name = uploaded_file.name
    file_size = int(uploaded_file.size)
    upload_sig = f"{file_name}:{file_size}"

    # 1. File extension & size validation
    ok, meta_err = validate_file_metadata(file_name, file_size)
    if not ok:
        st.error(meta_err)
        if st.session_state.get("last_logged_upload_sig") != upload_sig:
            log_dataset_upload(
                user_id=user["user_id"],
                dataset_name=file_name,
                file_size=file_size,
                sheet_count=0,
                total_records=0,
                upload_status="failed",
                validation_summary={"error": meta_err},
            )
            st.session_state["last_logged_upload_sig"] = upload_sig
        return

    # 2. Load Excel workbook & normalize sheet names
    try:
        with st.spinner("Reading Excel sheets and normalizing names..."):
            raw_dfs, loader_meta = load_excel_sheets(uploaded_file, file_name)
    except Exception:
        err_msg = (
            "Could not read the Excel workbook. Please ensure it is a valid, "
            "unencrypted `.xlsx` or `.xls` file."
        )
        st.error(err_msg)
        if st.session_state.get("last_logged_upload_sig") != upload_sig:
            log_dataset_upload(
                user_id=user["user_id"],
                dataset_name=file_name,
                file_size=file_size,
                sheet_count=0,
                total_records=0,
                upload_status="failed",
                validation_summary={"error": "Unreadable Excel workbook"},
            )
            st.session_state["last_logged_upload_sig"] = upload_sig
        return

    # 3. Clean data & normalize columns
    cleaned_dfs, cleaning_reports = clean_all_sheets(raw_dfs)

    # 4. Validate required sheets, columns & types
    validation_result = validate_workbook(cleaned_dfs, loader_meta, cleaning_reports)

    # 5. Validate cross-sheet relationships
    relationship_results = validate_relationships(cleaned_dfs)
    rel_warnings = sum(1 for r in relationship_results if r["Status"] == "Warning")
    validation_result["summary"]["relationship_warnings"] = rel_warnings

    # 6. Log upload metadata once per file selection
    upload_status = "success" if validation_result["is_valid"] else "failed"
    if st.session_state.get("last_logged_upload_sig") != upload_sig:
        log_dataset_upload(
            user_id=user["user_id"],
            dataset_name=file_name,
            file_size=file_size,
            sheet_count=loader_meta["raw_sheet_count"],
            total_records=validation_result["total_records"],
            upload_status=upload_status,
            validation_summary=validation_result["summary"],
        )
        st.session_state["last_logged_upload_sig"] = upload_sig

    # 7. Display validation feedback
    if validation_result["is_valid"]:
        st.session_state["healthcare_data"] = cleaned_dfs
        st.session_state["dataset_name"] = file_name
        st.session_state["validation_report"] = validation_result
        st.success(
            f"Dataset **{file_name}** validated and loaded into your session! "
            f"({validation_result['total_records']:,} total records across "
            f"{len(cleaned_dfs)} healthcare sheets)."
        )
    else:
        st.error("Dataset validation failed. Please review the issues below:")
        for err in validation_result["errors"]:
            st.error(f"- {err}")

    for warn in validation_result["warnings"]:
        st.warning(f"- {warn}")

    # Sheet summary table
    if validation_result["sheet_stats"]:
        st.subheader("Sheet Summary (Rows, Columns, Missing Values & Duplicates)")
        st.dataframe(validation_result["sheet_stats"], use_container_width=True, hide_index=True)

    # Cleaning details
    renamed_notes: List[str] = []
    for sheet_key, rep in cleaning_reports.items():
        if rep.get("renamed_columns"):
            label = config.EXPECTED_SHEETS.get(sheet_key, sheet_key)
            renamed_notes.append(f"**{label}:** {', '.join(rep['renamed_columns'])}")

    if renamed_notes:
        with st.expander("Column Whitespace Normalization Applied", expanded=False):
            for note in renamed_notes:
                st.markdown(f"- {note}")

    # Relationship validation table
    st.subheader("Healthcare Table Relationship Integrity")
    st.dataframe(relationship_results, use_container_width=True, hide_index=True)

    # Data previews
    if cleaned_dfs:
        st.subheader("Dataset Preview (First 10 Rows per Sheet)")
        for sheet_key, df in cleaned_dfs.items():
            label = config.EXPECTED_SHEETS.get(sheet_key, sheet_key)
            with st.expander(f"{label} — {len(df):,} rows × {len(df.columns)} columns"):
                st.dataframe(df.head(10), use_container_width=True)


def render_upload_history_page() -> None:
    """Display the authenticated user's own dataset upload history from MongoDB."""
    if not require_user():
        return

    user = get_current_user()
    if user is None:
        return

    st.header("My Upload History")
    st.caption(
        "Shows metadata for your previous dataset uploads. "
        "For privacy, raw medical records are not stored in MongoDB."
    )

    user_oid = to_object_id(user.get("user_id"))
    if user_oid is None:
        st.error("Unable to verify your user ID.")
        return

    try:
        uploads_col = get_collection(config.COLLECTION_DATASET_UPLOADS)
        records = list(
            uploads_col.find({"user_id": user_oid}).sort("uploaded_at", DESCENDING).limit(100)
        )
    except (PyMongoError, ValueError):
        st.error("Unable to load upload history from MongoDB right now.")
        return

    if not records:
        st.info("You have not uploaded any datasets yet.")
        return

    rows: List[Dict[str, Any]] = []
    for rec in records:
        uploaded_at = rec.get("uploaded_at")
        date_str = (
            uploaded_at.strftime("%Y-%m-%d %H:%M UTC")
            if uploaded_at is not None
            else "—"
        )
        summary = rec.get("validation_summary") or {}
        summary_text = (
            f"Errors: {summary.get('error_count', 0)}, "
            f"Warnings: {summary.get('warning_count', 0)}, "
            f"Rel. Warnings: {summary.get('relationship_warnings', 0)}"
        )
        if "error" in summary:
            summary_text = str(summary["error"])

        rows.append(
            {
                "Dataset Name": rec.get("dataset_name", "—"),
                "Upload Date": date_str,
                "File Size": _format_file_size(int(rec.get("file_size", 0))),
                "Sheets": int(rec.get("sheet_count", 0)),
                "Total Records": f"{int(rec.get('total_records', 0)):,}",
                "Status": str(rec.get("upload_status", "—")).upper(),
                "Validation Summary": summary_text,
            }
        )

    st.dataframe(rows, use_container_width=True, hide_index=True)
