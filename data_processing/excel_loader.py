"""
Excel workbook loader and sheet-name normalizer for the Healthcare Data Analytics Platform.

Reads `.xlsx` and `.xls` files using Pandas and OpenPyXL/xlrd, normalizes
sheet names (including emoji-prefixed names like `👤 Patient`), and preserves
extra sheets/columns without rejecting valid workbooks.
"""

import re
from typing import Any, Dict, IO, Optional, Tuple
import pandas as pd

import config

# Maps cleaned lowercase sheet names (without emojis/extra spaces) to internal keys
CANONICAL_SHEET_ALIASES = {
    "patient": "patient",
    "patients": "patient",
    "doctor": "doctor",
    "doctors": "doctor",
    "visit": "visit",
    "visits": "visit",
    "treatment": "treatment",
    "treatments": "treatment",
    "lab test": "lab_test",
    "lab tests": "lab_test",
    "lab_test": "lab_test",
    "lab": "lab_test",
    "department": "department",
    "departments": "department",
    "billing": "billing",
    "billings": "billing",
}


def validate_file_metadata(file_name: str, file_size: int) -> Tuple[bool, str]:
    """Validate uploaded Excel file extension and maximum allowed size."""
    lower_name = (file_name or "").strip().lower()
    if not lower_name.endswith(config.ALLOWED_EXCEL_EXTENSIONS):
        allowed = ", ".join(config.ALLOWED_EXCEL_EXTENSIONS)
        return False, f"Unsupported file format. Please upload an Excel file ({allowed})."

    if file_size <= 0:
        return False, "The uploaded file appears to be empty."

    if file_size > config.MAX_UPLOAD_SIZE_BYTES:
        return (
            False,
            f"File size exceeds the {config.MAX_UPLOAD_SIZE_MB} MB limit. "
            "Please upload a smaller workbook.",
        )

    return True, ""


def normalize_sheet_name(raw_name: str) -> Optional[str]:
    """Map a raw Excel sheet name (including emoji prefixes) to a standardized key.

    Returns:
        Optional[str]: Standardized key (e.g., 'patient', 'lab_test') or None if unrecognized.
    """
    trimmed = (raw_name or "").strip()

    # 1. Exact match against configured expected sheet names
    for internal_key, expected_name in config.EXPECTED_SHEETS.items():
        if trimmed == expected_name:
            return internal_key

    # 2. Strip emojis / non-ASCII symbols, collapse spaces, and lowercase
    ascii_only = re.sub(r"[^\x20-\x7E]+", " ", trimmed)
    collapsed = re.sub(r"\s+", " ", ascii_only).strip().lower()
    return CANONICAL_SHEET_ALIASES.get(collapsed)


def load_excel_sheets(
    file_obj: IO[bytes],
    file_name: str,
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
    """Read all sheets from an Excel file and map recognized healthcare sheets.

    Returns:
        Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
            - Dictionary of standardized_key -> DataFrame
            - Loader metadata (raw_sheet_count, recognized_sheets, extra_sheets, missing_sheets)
    """
    lower_name = (file_name or "").strip().lower()
    engine = "xlrd" if lower_name.endswith(".xls") else "openpyxl"

    raw_sheets: Dict[str, pd.DataFrame] = pd.read_excel(
        file_obj,
        sheet_name=None,
        engine=engine,
    )

    mapped_sheets: Dict[str, pd.DataFrame] = {}
    extra_sheets = []

    for raw_name, df in raw_sheets.items():
        internal_key = normalize_sheet_name(str(raw_name))
        if internal_key is not None and internal_key not in mapped_sheets:
            mapped_sheets[internal_key] = df.copy()
        else:
            extra_sheets.append(str(raw_name))

    missing_sheets = [
        key for key in config.EXPECTED_SHEETS.keys() if key not in mapped_sheets
    ]

    metadata = {
        "raw_sheet_count": len(raw_sheets),
        "raw_sheet_names": [str(name) for name in raw_sheets.keys()],
        "recognized_sheets": list(mapped_sheets.keys()),
        "extra_sheets": extra_sheets,
        "missing_sheets": missing_sheets,
    }
    return mapped_sheets, metadata
