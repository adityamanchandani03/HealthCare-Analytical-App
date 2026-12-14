"""
PDF analytical report generator using ReportLab and Kaleido chart images.

Includes application title, dataset metadata, active filters, KPI summary,
key observations, analytical tables, and embedded Plotly chart PNGs.
"""

import io
from typing import Any, Dict, List, Optional
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import config
from reports.export_utils import MODULE_ORDER, figure_to_png_bytes


def _df_to_rl_table(df: pd.DataFrame, max_rows: int = 15) -> Table:
    """Convert a pandas DataFrame into a styled ReportLab Table."""
    trimmed = df.head(max_rows).copy()
    headers = [str(c) for c in trimmed.columns]
    rows = [[str(val) for val in row] for row in trimmed.values.tolist()]
    data = [headers] + rows

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(config.THEME_COLORS["primary"])),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def generate_pdf_report(
    bundle: Dict[str, Any],
    selected_modules: Optional[List[str]] = None,
    include_charts: bool = True,
) -> bytes:
    """Build a multi-section PDF analytical report and return PDF bytes."""
    modules_to_include = selected_modules if selected_modules else MODULE_ORDER
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        textColor=colors.HexColor(config.THEME_COLORS["primary"]),
        fontSize=18,
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        textColor=colors.HexColor(config.THEME_COLORS["secondary"]),
        fontSize=13,
        spaceBefore=12,
        spaceAfter=6,
    )
    normal = styles["Normal"]

    story: List[Any] = []

    # 1. Header & Metadata
    story.append(Paragraph(f"{config.APP_NAME} — Analytical Report", title_style))
    story.append(Paragraph(f"<b>Dataset:</b> {bundle['dataset_name']}", normal))
    story.append(Paragraph(f"<b>Generated At:</b> {bundle['generated_at']}", normal))

    filters = bundle.get("active_filters") or {}
    if filters:
        filter_text = "; ".join(f"{k}: {', '.join(map(str, v))}" for k, v in filters.items())
    else:
        filter_text = "None (Full Dataset)"
    story.append(Paragraph(f"<b>Selected Filters:</b> {filter_text}", normal))
    story.append(Spacer(1, 12))

    # 2. Key Observations
    story.append(Paragraph("Key Observations", h2_style))
    for obs in bundle.get("observations", []):
        story.append(Paragraph(f"• {obs}", normal))
    story.append(Spacer(1, 10))

    # 3. KPI Summary Table
    story.append(Paragraph("KPI Summary", h2_style))
    story.append(_df_to_rl_table(bundle["kpi_df"], max_rows=20))
    story.append(Spacer(1, 12))

    # 4. Module Sections
    modules_dict = bundle.get("modules", {})
    for mod_name in modules_to_include:
        mod_data = modules_dict.get(mod_name)
        if not mod_data:
            continue

        story.append(Paragraph(mod_name, h2_style))

        if include_charts and mod_data.get("chart") is not None:
            img_bytes, img_err = figure_to_png_bytes(mod_data["chart"], width=800, height=400)
            if img_bytes:
                story.append(Image(io.BytesIO(img_bytes), width=460, height=230))
                story.append(Spacer(1, 8))
            elif img_err:
                story.append(Paragraph(f"<i>[Chart image skipped: {img_err}]</i>", normal))

        for table_name, df in mod_data.get("tables", {}).items():
            if isinstance(df, pd.DataFrame) and not df.empty:
                story.append(Paragraph(f"<b>{table_name}</b>", normal))
                story.append(Spacer(1, 3))
                story.append(_df_to_rl_table(df, max_rows=12))
                story.append(Spacer(1, 8))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
