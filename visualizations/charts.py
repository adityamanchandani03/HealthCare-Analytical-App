"""
Reusable Plotly visualization helpers for the Healthcare Data Analytics Platform.

Centralizes Bar, Horizontal Bar, Line, Area, Pie, Donut, Histogram, and Scatter
chart builders using consistent healthcare theme colors from `config.py`.
"""

from typing import Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config

HEALTHCARE_PALETTE = [
    config.THEME_COLORS["primary"],
    config.THEME_COLORS["secondary"],
    config.THEME_COLORS["accent"],
    "#0EA5E9",
    "#10B981",
    "#F59E0B",
    "#6366F1",
    "#EC4899",
]


def _apply_common_layout(fig: go.Figure, title: str) -> go.Figure:
    """Apply consistent title, margins, and clean template to a Plotly figure."""
    fig.update_layout(
        title=dict(text=title, x=0.02, font=dict(size=16)),
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
    )
    return fig


def create_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    horizontal: bool = False,
    color: Optional[str] = None,
) -> Optional[go.Figure]:
    """Create a vertical or horizontal Plotly bar chart."""
    if df is None or df.empty or x not in df.columns or y not in df.columns:
        return None

    if horizontal:
        fig = px.bar(
            df,
            x=y,
            y=x,
            orientation="h",
            color=color,
            color_discrete_sequence=HEALTHCARE_PALETTE,
        )
    else:
        fig = px.bar(
            df,
            x=x,
            y=y,
            color=color,
            color_discrete_sequence=HEALTHCARE_PALETTE,
        )

    return _apply_common_layout(fig, title)


def create_line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: Optional[str] = None,
) -> Optional[go.Figure]:
    """Create a Plotly line chart with markers."""
    if df is None or df.empty or x not in df.columns or y not in df.columns:
        return None

    fig = px.line(
        df,
        x=x,
        y=y,
        color=color,
        markers=True,
        color_discrete_sequence=HEALTHCARE_PALETTE,
    )
    return _apply_common_layout(fig, title)


def create_area_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: Optional[str] = None,
) -> Optional[go.Figure]:
    """Create a Plotly area chart."""
    if df is None or df.empty or x not in df.columns or y not in df.columns:
        return None

    fig = px.area(
        df,
        x=x,
        y=y,
        color=color,
        color_discrete_sequence=HEALTHCARE_PALETTE,
    )
    return _apply_common_layout(fig, title)


def create_pie_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    title: str,
    hole: float = 0.0,
) -> Optional[go.Figure]:
    """Create a Plotly pie chart (hole=0) or donut chart (hole>0)."""
    if df is None or df.empty or names not in df.columns or values not in df.columns:
        return None

    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=hole,
        color_discrete_sequence=HEALTHCARE_PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _apply_common_layout(fig, title)


def create_histogram(
    series: pd.Series,
    title: str,
    xaxis_title: str = "Value",
    nbins: int = 20,
) -> Optional[go.Figure]:
    """Create a Plotly histogram from a numeric pandas Series."""
    if series is None or series.dropna().empty:
        return None

    df = pd.DataFrame({xaxis_title: series.dropna()})
    fig = px.histogram(
        df,
        x=xaxis_title,
        nbins=nbins,
        color_discrete_sequence=[config.THEME_COLORS["primary"]],
    )
    return _apply_common_layout(fig, title)


def create_scatter_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: Optional[str] = None,
) -> Optional[go.Figure]:
    """Create a Plotly scatter plot."""
    if df is None or df.empty or x not in df.columns or y not in df.columns:
        return None

    fig = px.scatter(
        df,
        x=x,
        y=y,
        color=color,
        color_discrete_sequence=HEALTHCARE_PALETTE,
    )
    return _apply_common_layout(fig, title)


def render_chart_or_empty(
    fig: Optional[go.Figure],
    empty_message: str = "No data available to display this chart.",
) -> None:
    """Render a Plotly chart in Streamlit, or show a clean info message if empty."""
    if fig is None:
        st.info(empty_message)
    else:
        st.plotly_chart(fig, use_container_width=True)
