"""
Central configuration module for the Healthcare Data Analytics Platform.

Loads environment variables from `.env` using `python-dotenv` and defines
application-wide constants such as database settings, upload limits,
healthcare Excel sheet mappings, and theme colors.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (healthcare_analytics/)
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from the .env file in the project root
load_dotenv(dotenv_path=BASE_DIR / ".env")


# ---------------------------------------------------------------------------
# Application Metadata
# ---------------------------------------------------------------------------
APP_NAME = os.getenv("APP_NAME", "Healthcare Data Analytics Platform")
APP_ICON = "🏥"
APP_VERSION = "1.0.0"


# ---------------------------------------------------------------------------
# MongoDB Configuration (Used in Stage 2 onwards)
# ---------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "healthcare_analytics")

# Collection names defined in the database design
COLLECTION_USERS = "users"
COLLECTION_LOGIN_LOGS = "login_logs"
COLLECTION_DATASET_UPLOADS = "dataset_uploads"
COLLECTION_ADMIN_LOGS = "admin_logs"


# ---------------------------------------------------------------------------
# Initial Admin Bootstrap Settings (Used in Stage 3)
# ---------------------------------------------------------------------------
INITIAL_ADMIN_NAME = os.getenv("INITIAL_ADMIN_NAME", "Platform Admin")
INITIAL_ADMIN_EMAIL = os.getenv("INITIAL_ADMIN_EMAIL", "")
INITIAL_ADMIN_PASSWORD = os.getenv("INITIAL_ADMIN_PASSWORD", "")


# ---------------------------------------------------------------------------
# File Upload Settings (Used in Stage 5)
# ---------------------------------------------------------------------------
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_EXCEL_EXTENSIONS = (".xlsx", ".xls")


# ---------------------------------------------------------------------------
# Standardized Healthcare Sheet Names
# Maps standardized internal keys to the expected workbook sheet names
# (including emoji-prefixed sheet names).
# ---------------------------------------------------------------------------
EXPECTED_SHEETS = {
    "patient": "👤 Patient",
    "doctor": "👨‍⚕️ Doctor",
    "visit": "🏥 Visit",
    "treatment": "💊 Treatment",
    "lab_test": "🧪 Lab Test",
    "department": "🏢 Department",
    "billing": "💳 Billing",
}


# ---------------------------------------------------------------------------
# UI Theme Colors (Consistent Healthcare Palette)
# ---------------------------------------------------------------------------
THEME_COLORS = {
    "primary": "#0F766E",      # Deep medical teal
    "secondary": "#0284C7",    # Clean clinical blue
    "accent": "#14B8A6",       # Bright teal accent
    "success": "#16A34A",      # Success green
    "warning": "#D97706",      # Amber warning
    "danger": "#DC2626",       # Alert red
    "neutral": "#475569",      # Slate text
}
