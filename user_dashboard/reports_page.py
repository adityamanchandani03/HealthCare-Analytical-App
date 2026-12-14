"""
Download Reports page for the User Dashboard.

Supports exporting complete, module-specific, or filtered reports in PDF,
Excel, CSV, and PNG formats.
"""

from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st

from authentication.role_manager import require_user
from reports.excel_report import generate_excel_report
from reports.export_utils import (
    MODULE_ORDER,
    build_report_bundle,
    dataframe_to_csv_bytes,
    figure_to_png_bytes,
)
from reports.pdf_report import generate_pdf_report


def render_reports_page(
    filtered_data: Optional[Dict[str, pd.DataFrame]],
    active_filters: Optional[Dict[str, List[Any]]] = None,
) -> None:
    """Render the Download Reports page."""
    if not require_user():
        return

    if not isinstance(filtered_data, dict) or not filtered_data:
        st.info("Please upload a healthcare Excel workbook on **Upload Dataset** first.")
        return

    st.header("Download Analytical Reports")
    st.caption(
        "Export complete or module-specific reports reflecting your currently "
        "active filters in PDF, Excel, CSV, or PNG format."
    )

    dataset_name = st.session_state.get("dataset_name", "Healthcare Dataset")
    bundle = build_report_bundle(
        filtered_data=filtered_data,
        active_filters=active_filters,
        dataset_name=dataset_name,
    )

    # 1. Select scope (Complete vs Module-specific)
    selected_modules = st.multiselect(
        "Select Modules to Include in PDF / Excel Report",
        options=MODULE_ORDER,
        default=MODULE_ORDER,
    )

    if not selected_modules:
        st.warning("Select at least one module above to generate PDF or Excel reports.")

    col_pdf, col_xl, col_kpi = st.columns(3)

    with col_pdf:
        st.subheader("PDF Report")
        include_charts = st.checkbox("Embed Charts (PNG)", value=True)
        if st.button("Prepare PDF Report", disabled=not selected_modules, use_container_width=True):
            try:
                with st.spinner("Generating PDF report..."):
                    pdf_bytes = generate_pdf_report(
                        bundle,
                        selected_modules=selected_modules,
                        include_charts=include_charts,
                    )
                st.session_state["prepared_pdf_bytes"] = pdf_bytes
                st.success("PDF ready for download.")
            except Exception as exc:
                st.error(f"Could not generate PDF report: {exc}")

        if st.session_state.get("prepared_pdf_bytes"):
            st.download_button(
                "Download PDF",
                data=st.session_state["prepared_pdf_bytes"],
                file_name="healthcare_analytics_report.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

    with col_xl:
        st.subheader("Excel Workbook")
        if st.button("Prepare Excel Report", disabled=not selected_modules, use_container_width=True):
            try:
                with st.spinner("Generating Excel workbook..."):
                    xl_bytes = generate_excel_report(bundle, selected_modules=selected_modules)
                st.session_state["prepared_excel_bytes"] = xl_bytes
                st.success("Excel workbook ready.")
            except Exception as exc:
                st.error(f"Could not generate Excel report: {exc}")

        if st.session_state.get("prepared_excel_bytes"):
            st.download_button(
                "Download Excel (.xlsx)",
                data=st.session_state["prepared_excel_bytes"],
                file_name="healthcare_analytics_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
            )

    with col_kpi:
        st.subheader("KPI Summary (CSV)")
        kpi_csv = dataframe_to_csv_bytes(bundle["kpi_df"])
        st.download_button(
            "Download KPI Summary (CSV)",
            data=kpi_csv,
            file_name="kpi_summary.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()

    # 2. Individual Table (CSV) & Individual Chart (PNG) exports
    left, right = st.columns(2)

    with left:
        st.subheader("Export Individual Analytical Table (CSV)")
        mod_for_csv = st.selectbox("Module", options=MODULE_ORDER, key="csv_mod_select")
        tables_map = bundle["modules"][mod_for_csv]["tables"]
        non_empty_tables = {k: v for k, v in tables_map.items() if isinstance(v, pd.DataFrame) and not v.empty}
        if non_empty_tables:
            chosen_table = st.selectbox("Table", options=list(non_empty_tables.keys()), key="csv_table_select")
            table_df = non_empty_tables[chosen_table]
            st.dataframe(table_df.head(10), use_container_width=True, hide_index=True)
            st.download_button(
                "Download Table (CSV)",
                data=dataframe_to_csv_bytes(table_df),
                file_name=f"{chosen_table.lower().replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No non-empty tables in this module under current filters.")

    with right:
        st.subheader("Export Individual Chart (PNG)")
        mod_for_png = st.selectbox("Module Chart", options=MODULE_ORDER, key="png_mod_select")
        fig = bundle["modules"][mod_for_png].get("chart")
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True)
            img_bytes, img_err = figure_to_png_bytes(fig)
            if img_bytes:
                st.download_button(
                    "Download Chart (PNG)",
                    data=img_bytes,
                    file_name=f"{mod_for_png.lower().replace(' ', '_')}.png",
                    mime="image/png",
                    use_container_width=True,
                )
            else:
                st.warning(img_err)
        else:
            st.info("No chart available for this module under current filters.")
