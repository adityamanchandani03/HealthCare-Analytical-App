"""
Safe interactive Chart Customization page for the User Dashboard.

Allows users to build custom Plotly charts or tables strictly from whitelisted
dataset columns and approved chart types—never executing user-entered code.
"""

from typing import Dict, Optional
import pandas as pd
import streamlit as st

import config
from authentication.role_manager import require_user
from visualizations import charts

SUPPORTED_CHART_TYPES = [
    "Bar Chart",
    "Horizontal Bar Chart",
    "Line Chart",
    "Pie Chart",
    "Donut Chart",
    "Scatter Plot",
    "Area Chart",
    "Table",
]


def prepare_custom_chart_data(
    df: pd.DataFrame,
    chart_type: str,
    x_col: str,
    y_option: str,
    agg_func: str,
    sort_order: str,
    top_n: int,
) -> pd.DataFrame:
    """Safely aggregate or slice approved columns for custom chart rendering."""
    if df is None or df.empty or x_col not in df.columns:
        return pd.DataFrame()

    if chart_type == "Scatter Plot":
        if y_option == "Record Count" or y_option not in df.columns:
            raise ValueError("Scatter Plot requires selecting an actual numeric Y-axis column.")
        subset = df[[x_col, y_option]].dropna().copy()
        if top_n > 0:
            subset = subset.head(top_n * 10)
        return subset

    if y_option == "Record Count":
        grouped = df[x_col].dropna().astype(str).value_counts().reset_index()
        grouped.columns = [x_col, "Record Count"]
        metric_col = "Record Count"
    else:
        if y_option not in df.columns:
            raise ValueError("Selected Y-axis column is not available in this sheet.")
        temp = df[[x_col, y_option]].copy()
        temp[y_option] = pd.to_numeric(temp[y_option], errors="coerce")
        temp = temp.dropna(subset=[x_col, y_option])
        if temp.empty:
            return pd.DataFrame()
        if agg_func == "Average":
            grouped = temp.groupby(x_col, as_index=False)[y_option].mean()
        else:
            grouped = temp.groupby(x_col, as_index=False)[y_option].sum()
        grouped[y_option] = grouped[y_option].round(2)
        metric_col = y_option

    if sort_order == "Descending":
        grouped = grouped.sort_values(metric_col, ascending=False)
    elif sort_order == "Ascending":
        grouped = grouped.sort_values(metric_col, ascending=True)

    if top_n > 0:
        grouped = grouped.head(top_n)

    return grouped.reset_index(drop=True)


def render_customization_page(filtered_data: Optional[Dict[str, pd.DataFrame]]) -> None:
    """Render the Customize Charts page."""
    if not require_user():
        return

    if not isinstance(filtered_data, dict) or not filtered_data:
        st.info("Please upload a healthcare Excel workbook on **Upload Dataset** first.")
        return

    st.header("Customize Charts")
    st.caption(
        "Build custom visualizations safely using approved dataset columns and "
        "interactive options."
    )

    available_sheets = [k for k, df in filtered_data.items() if isinstance(df, pd.DataFrame) and not df.empty]
    if not available_sheets:
        st.warning("No non-empty sheets available under the current filters.")
        return

    sheet_labels = {k: config.EXPECTED_SHEETS.get(k, k) for k in available_sheets}

    col_left, col_right = st.columns([1, 2])

    with col_left:
        selected_sheet = st.selectbox(
            "1. Select Analysis Module / Sheet",
            options=available_sheets,
            format_func=lambda k: sheet_labels.get(k, k),
        )
        df = filtered_data[selected_sheet]
        valid_columns = list(df.columns)
        numeric_columns = [
            col for col in valid_columns if pd.api.types.is_numeric_dtype(df[col])
        ]

        chart_type = st.selectbox("2. Select Chart Type", options=SUPPORTED_CHART_TYPES)
        x_col = st.selectbox("3. Select X-Axis / Category", options=valid_columns)

        y_choices = numeric_columns if chart_type == "Scatter Plot" else ["Record Count"] + numeric_columns
        if not y_choices:
            st.error("No numeric columns available for a Scatter Plot in this sheet.")
            return

        y_option = st.selectbox("4. Select Y-Axis / Metric", options=y_choices)

        agg_func = "Sum"
        if y_option != "Record Count" and chart_type != "Scatter Plot":
            agg_func = st.radio("Aggregation", options=["Sum", "Average"], horizontal=True)

        sort_order = st.selectbox("5. Sort Order", options=["Descending", "Ascending", "None"])
        top_n = st.slider("6. Top N Categories (0 = All)", min_value=0, max_value=50, value=15, step=5)
        custom_title = st.text_input(
            "7. Custom Chart Title",
            value=f"{y_option} by {x_col}",
        ).strip() or f"{y_option} by {x_col}"

    with col_right:
        try:
            plot_df = prepare_custom_chart_data(
                df=df,
                chart_type=chart_type,
                x_col=x_col,
                y_option=y_option,
                agg_func=agg_func,
                sort_order=sort_order,
                top_n=top_n,
            )
        except ValueError as exc:
            st.error(str(exc))
            return

        if plot_df.empty:
            st.info("No matching records available for this chart configuration.")
            return

        if chart_type == "Table":
            st.subheader(custom_title)
            st.dataframe(plot_df, use_container_width=True, hide_index=True)
            csv_bytes = plot_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download Table (CSV)",
                data=csv_bytes,
                file_name="custom_table.csv",
                mime="text/csv",
            )
            return

        y_col_name = y_option
        fig = None
        if chart_type == "Bar Chart":
            fig = charts.create_bar_chart(plot_df, x_col, y_col_name, custom_title)
        elif chart_type == "Horizontal Bar Chart":
            fig = charts.create_bar_chart(plot_df, x_col, y_col_name, custom_title, horizontal=True)
        elif chart_type == "Line Chart":
            fig = charts.create_line_chart(plot_df, x_col, y_col_name, custom_title)
        elif chart_type == "Area Chart":
            fig = charts.create_area_chart(plot_df, x_col, y_col_name, custom_title)
        elif chart_type == "Pie Chart":
            fig = charts.create_pie_chart(plot_df, x_col, y_col_name, custom_title, hole=0.0)
        elif chart_type == "Donut Chart":
            fig = charts.create_pie_chart(plot_df, x_col, y_col_name, custom_title, hole=0.45)
        elif chart_type == "Scatter Plot":
            fig = charts.create_scatter_chart(plot_df, x_col, y_col_name, custom_title)

        charts.render_chart_or_empty(fig)

        if fig is not None:
            try:
                png_bytes = fig.to_image(format="png")
                st.download_button(
                    "Download Chart (PNG)",
                    data=png_bytes,
                    file_name="custom_chart.png",
                    mime="image/png",
                )
            except Exception:
                st.caption("PNG export via Kaleido is unavailable in this environment; interactive chart is ready above.")
