"""
Multi-sheet Excel analytical report generator using Pandas and OpenPyXL.

Creates separate, cleanly formatted worksheets for KPI Summary, Active Filters,
Key Observations, and each selected healthcare analytics table.
"""

import io
import re
from typing import Any, Dict, List, Optional
import pandas as pd
from openpyxl.styles import Font

from reports.export_utils import MODULE_ORDER


def _sanitize_sheet_name(raw_name: str, used_names: set[str]) -> str:
    """Sanitize worksheet title to satisfy Excel's 31-char and character rules."""
    cleaned = re.sub(r"[\\/?*\[\]:]", " ", raw_name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)[:31] or "Sheet"

    candidate = cleaned
    counter = 1
    while candidate in used_names:
        suffix = f"_{counter}"
        candidate = f"{cleaned[: 31 - len(suffix)]}{suffix}"
        counter += 1

    used_names.add(candidate)
    return candidate


def _style_worksheet(ws) -> None:
    """Apply bold headers and reasonable column widths to an OpenPyXL worksheet."""
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for col_cells in ws.columns:
        max_len = 0
        col_letter = col_cells[0].column_letter
        for cell in col_cells:
            val_len = len(str(cell.value or ""))
            if val_len > max_len:
                max_len = val_len
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 42)


def generate_excel_report(
    bundle: Dict[str, Any],
    selected_modules: Optional[List[str]] = None,
) -> bytes:
    """Build a multi-sheet Excel workbook from a report bundle and return bytes."""
    modules_to_include = selected_modules if selected_modules else MODULE_ORDER
    buffer = io.BytesIO()
    used_names: set[str] = set()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        # 1. KPI Summary sheet
        kpi_sheet = _sanitize_sheet_name("KPI Summary", used_names)
        bundle["kpi_df"].to_excel(writer, sheet_name=kpi_sheet, index=False)

        # 2. Metadata, Filters & Observations sheet
        meta_rows = [
            {"Item": "Dataset Name", "Details": bundle["dataset_name"]},
            {"Item": "Generated At", "Details": bundle["generated_at"]},
        ]
        filters = bundle.get("active_filters") or {}
        if filters:
            for f_key, f_vals in filters.items():
                meta_rows.append({"Item": f"Filter: {f_key}", "Details": ", ".join(map(str, f_vals))})
        else:
            meta_rows.append({"Item": "Active Filters", "Details": "None (Full Dataset)"})

        for idx, obs in enumerate(bundle.get("observations", []), start=1):
            meta_rows.append({"Item": f"Observation {idx}", "Details": obs})

        meta_sheet = _sanitize_sheet_name("Report Info", used_names)
        pd.DataFrame(meta_rows).to_excel(writer, sheet_name=meta_sheet, index=False)

        # 3. Module tables
        modules_dict = bundle.get("modules", {})
        for mod_name in modules_to_include:
            mod_data = modules_dict.get(mod_name)
            if not mod_data:
                continue
            for table_name, df in mod_data.get("tables", {}).items():
                if isinstance(df, pd.DataFrame) and not df.empty:
                    sheet_name = _sanitize_sheet_name(table_name, used_names)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)

        # Style all created sheets
        for ws in writer.book.worksheets:
            _style_worksheet(ws)

    buffer.seek(0)
    return buffer.getvalue()
