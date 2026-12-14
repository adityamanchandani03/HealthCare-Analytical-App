# API and Modules Reference — Healthcare Data Analytics Platform

> **Important Rule:** Only modules and functions that currently exist in code are documented as **Implemented**. Modules belonging to upcoming stages are listed with their planned responsibilities and marked **[Planned]**. This file is updated at the completion of every stage.

---

## 1. Currently Implemented Modules (Stages 1–9 — Complete)

### `config.py`
- **Status:** Implemented (Stage 1)
- **Purpose:** Centralizes environment variable loading (`python-dotenv`) and shared application constants (MongoDB names, upload limits, standardized healthcare sheet mapping, and UI theme colors).
- **Functions:** None (module-level configuration constants loaded via `load_dotenv()`).
- **Constants Provided:**
  - `BASE_DIR`, `APP_NAME`, `APP_ICON`, `APP_VERSION`
  - `MONGODB_URI`, `MONGODB_DB_NAME`, `COLLECTION_USERS`, `COLLECTION_LOGIN_LOGS`, `COLLECTION_DATASET_UPLOADS`, `COLLECTION_ADMIN_LOGS`
  - `INITIAL_ADMIN_NAME`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`
  - `MAX_UPLOAD_SIZE_MB`, `MAX_UPLOAD_SIZE_BYTES`, `ALLOWED_EXCEL_EXTENSIONS`
  - `EXPECTED_SHEETS`, `THEME_COLORS`
- **Dependencies:** `os`, `pathlib.Path`, `dotenv.load_dotenv`
- **Called By:** `app.py` (and future modules in Stages 2–9)

### `app.py`
- **Status:** Implemented (Stage 1, updated in Stages 2–4)
- **Purpose:** Streamlit application entry point. Configures page settings, renders the Login/Register authentication portal for unauthenticated visitors, and routes authenticated users via MongoDB-verified roles to `User Dashboard` or `Admin Dashboard`.
- **Functions:**
  - `configure_page() -> None`: Sets Streamlit page title, icon, layout (`wide`), and sidebar initial state using values from `config.py`.
  - `apply_base_styles() -> None`: Injects clean healthcare-themed CSS styling for headers and status cards.
  - `render_auth_portal() -> None`: Displays database status, Login tab, and Register tab.
  - `main() -> None`: Checks `is_authenticated()`, verifies role via `get_verified_role()`, and routes to `render_admin_dashboard()`, `render_user_dashboard()`, or clears invalid sessions.
- **Dependencies:** `streamlit`, `config`, `authentication.auth_utils`, `authentication.login`, `authentication.register`, `authentication.role_manager`, `database.mongodb`, `user_dashboard.navigation`, `admin_dashboard.navigation`
- **Called By:** Executed directly by Streamlit (`streamlit run app.py`)

### `database/mongodb.py`
- **Status:** Implemented (Stage 2)
- **Purpose:** Manages the cached PyMongo `MongoClient` connection to MongoDB Atlas and provides safe connectivity checks.
- **Functions:**
  - `get_mongo_client() -> MongoClient`: Validates `config.MONGODB_URI` and returns a cached `MongoClient` configured with `certifi` TLS CA support and 5-second timeouts.
  - `get_database() -> Database`: Returns the configured `healthcare_analytics` database handle.
  - `get_collection(collection_name: str) -> Collection`: Returns a handle to the specified MongoDB collection.
  - `check_connection() -> tuple[bool, str]`: Pings MongoDB (`admin.command("ping")`) and returns `(True, message)` or `(False, safe_error_message)` without leaking credentials.
  - `close_connection() -> None`: Closes and clears the cached `MongoClient`.
- **Dependencies:** `certifi`, `pymongo`, `config`
- **Called By:** `database/indexes.py`, `database/activity_logger.py`, `app.py`

### `database/indexes.py`
- **Status:** Implemented (Stage 2)
- **Purpose:** Idempotently creates the four required MongoDB collections (`users`, `login_logs`, `dataset_uploads`, `admin_logs`) and all performance/uniqueness indexes.
- **Functions:**
  - `ensure_collections(db: Optional[Database] = None) -> List[str]`: Creates any missing required collections and returns newly created names.
  - `create_indexes(db: Optional[Database] = None) -> Dict[str, List[str]]`: Creates unique and query indexes across all four collections.
  - `initialize_database() -> Dict[str, object]`: Runs `ensure_collections` and `create_indexes` and returns a summary dictionary.
- **Dependencies:** `pymongo`, `config`, `database.mongodb`
- **Called By:** `app.py` (and runnable directly via `python -m database.indexes`)

### `database/activity_logger.py`
- **Status:** Implemented (Stage 2)
- **Purpose:** Provides reusable UTC-timestamped event logging into `login_logs`, `dataset_uploads`, and `admin_logs` without storing passwords, tokens, or patient records.
- **Functions:**
  - `utc_now() -> datetime`: Returns current timezone-aware UTC datetime.
  - `to_object_id(value: Optional[Union[str, ObjectId]]) -> Optional[ObjectId]`: Safely converts a string ID or `ObjectId` into a BSON `ObjectId`.
  - `log_login_event(user_id, email, event_type) -> bool`: Inserts `login_success`, `logout`, or `login_failed` events into `login_logs`.
  - `log_dataset_upload(user_id, dataset_name, file_size, sheet_count, total_records, upload_status, validation_summary=None) -> bool`: Records Excel upload metadata and validation summary into `dataset_uploads`.
  - `log_admin_action(admin_id, action, target_user_id=None, details=None) -> bool`: Records administrative actions into `admin_logs`.
- **Dependencies:** `datetime`, `bson.ObjectId`, `pymongo`, `config`, `database.mongodb`
- **Called By:** `authentication/login.py`, `authentication/logout.py`, and planned for Stage 5 (`user_dashboard/upload.py`) and Stage 9 (`admin_dashboard/`)

### `authentication/auth_utils.py`
- **Status:** Implemented (Stage 3)
- **Purpose:** Centralizes input validation, `bcrypt` password hashing/verification, and Streamlit session state setup/cleanup.
- **Functions:**
  - `normalize_email(email: str) -> str`: Strips whitespace and lowercases email.
  - `validate_full_name(full_name: str) -> tuple[bool, str]`: Validates name length (2–100 chars).
  - `validate_email(email: str) -> tuple[bool, str]`: Validates email format against `EMAIL_REGEX`.
  - `validate_password(password: str) -> tuple[bool, str]`: Enforces length (8+ chars, <=72 bytes), uppercase, lowercase, digit, and special character rules.
  - `hash_password(password: str) -> str`: Generates a salted `bcrypt` hash string.
  - `verify_password(password: str, password_hash: str) -> bool`: Verifies plaintext password against a stored `bcrypt` hash.
  - `build_safe_user_session(user_doc: dict) -> dict`: Extracts non-sensitive user fields (`user_id`, `full_name`, `email`, `role`, `account_status`).
  - `set_authenticated_session(user_doc: dict) -> None`: Stores `authenticated` and safe `user` dictionary in `st.session_state`.
  - `is_authenticated() -> bool`: Checks whether the current session has a verified user.
  - `get_current_user() -> dict | None`: Returns the current safe user dictionary or `None`.
  - `clear_user_session() -> None`: Removes authentication, DataFrames, and filter keys from `st.session_state`.
- **Dependencies:** `re`, `bcrypt`, `streamlit`
- **Called By:** `authentication/register.py`, `authentication/login.py`, `authentication/logout.py`, `authentication/admin_setup.py`, `app.py`

### `authentication/register.py`
- **Status:** Implemented (Stage 3)
- **Purpose:** Handles public user registration with strict validation, duplicate email protection, `bcrypt` hashing, and enforced `role="user"`.
- **Functions:**
  - `register_user(full_name, email, password, confirm_password) -> tuple[bool, str]`: Validates inputs, checks duplicate email, hashes password, and inserts new user into `users`.
  - `render_register_form() -> None`: Renders the Streamlit registration form.
- **Dependencies:** `streamlit`, `pymongo`, `config`, `authentication.auth_utils`, `database.activity_logger`, `database.mongodb`
- **Called By:** `app.py`

### `authentication/login.py`
- **Status:** Implemented (Stage 3)
- **Purpose:** Authenticates users against MongoDB, enforces active account status, updates `last_login`, logs login events, and initializes session state.
- **Functions:**
  - `authenticate_user(email, password) -> tuple[bool, str, dict | None]`: Verifies credentials, updates `last_login`, and records `login_success` or `login_failed`.
  - `render_login_form() -> None`: Renders the Streamlit login form and sets session state on success.
- **Dependencies:** `streamlit`, `pymongo`, `config`, `authentication.auth_utils`, `database.activity_logger`, `database.mongodb`
- **Called By:** `app.py`

### `authentication/logout.py`
- **Status:** Implemented (Stage 3)
- **Purpose:** Logs `logout` events and wipes sensitive session data.
- **Functions:**
  - `logout_user() -> None`: Logs `logout` and calls `clear_user_session()`.
  - `render_logout_button(key: str = "logout_btn") -> None`: Renders Logout button and reruns the app.
- **Dependencies:** `streamlit`, `authentication.auth_utils`, `database.activity_logger`
- **Called By:** `app.py` (and Stage 4 dashboards)

### `authentication/admin_setup.py`
- **Status:** Implemented (Stage 3)
- **Purpose:** Secure CLI/module setup for creating the initial administrator from `.env` credentials without allowing public admin signup.
- **Functions:**
  - `create_initial_admin(full_name=None, email=None, password=None) -> tuple[bool, str]`: Validates admin details, initializes indexes, enforces single-initial-admin safety, and inserts the admin account with `bcrypt`-hashed password.
- **Dependencies:** `pymongo`, `config`, `authentication.auth_utils`, `database.activity_logger`, `database.indexes`, `database.mongodb`
- **Called By:** Executed directly (`python -m authentication.admin_setup`)

### `authentication/role_manager.py`
- **Status:** Implemented (Stage 4)
- **Purpose:** Verifies user role and active account status directly against MongoDB and enforces role-based guards on every dashboard and admin operation.
- **Functions:**
  - `fetch_verified_user_role(user_id: str) -> tuple[bool, str | None, str | None]`: Queries MongoDB `users` for current `role` and `account_status` (fails closed on errors).
  - `get_verified_role() -> str | None`: Verifies current session user against MongoDB and syncs `st.session_state["user"]`.
  - `require_role(allowed_roles: tuple[str, ...]) -> bool`: Enforces authentication, active status, and role membership.
  - `require_admin() -> bool`: Allows access only to verified active admins.
  - `require_user() -> bool`: Allows access only to verified active standard users.
- **Dependencies:** `streamlit`, `pymongo`, `config`, `authentication.auth_utils`, `database.activity_logger`, `database.mongodb`
- **Called By:** `app.py`, `user_dashboard/navigation.py`, `user_dashboard/overview.py`, `admin_dashboard/navigation.py`, `admin_dashboard/overview.py`

### `user_dashboard/overview.py`
- **Status:** Implemented (Stage 4)
- **Purpose:** Renders User Dashboard KPI cards and dataset readiness summary.
- **Functions:**
  - `render_user_overview() -> None`: Enforces `require_user()` and displays 6 KPI metrics (populated dynamically when `healthcare_data` is loaded in Stage 5+).
- **Dependencies:** `pandas`, `streamlit`, `config`, `authentication.role_manager`
- **Called By:** `user_dashboard/navigation.py`

### `user_dashboard/navigation.py`
- **Status:** Implemented (Stage 4)
- **Purpose:** Sidebar navigation and page router for the User Dashboard.
- **Functions:**
  - `render_stage_placeholder(page_name: str, target_stage: str) -> None`: Displays Stage 5–8 placeholders for upcoming user pages.
  - `render_user_dashboard() -> None`: Enforces `require_user()`, renders sidebar navigation, dataset indicator, Logout button, and active page.
- **Dependencies:** `streamlit`, `config`, `authentication.auth_utils`, `authentication.logout`, `authentication.role_manager`, `user_dashboard.overview`
- **Called By:** `app.py`

### `admin_dashboard/overview.py`
- **Status:** Implemented (Stage 4)
- **Purpose:** Renders Admin Dashboard platform-level KPI cards from MongoDB metadata collections (`users`, `login_logs`, `dataset_uploads`) without exposing medical records.
- **Functions:**
  - `fetch_admin_overview_kpis() -> dict[str, int]`: Queries total users, 30-day active users, total successful logins, total uploads, successful uploads, and failed uploads.
  - `render_admin_overview() -> None`: Enforces `require_admin()` and displays the 6 KPI cards.
- **Dependencies:** `datetime`, `streamlit`, `pymongo`, `config`, `authentication.role_manager`, `database.activity_logger`, `database.mongodb`
- **Called By:** `admin_dashboard/navigation.py`

### `admin_dashboard/navigation.py`
- **Status:** Implemented (Stage 4)
- **Purpose:** Sidebar navigation and page router for the Admin Dashboard.
- **Functions:**
  - `render_admin_stage_placeholder(page_name: str, target_stage: str) -> None`: Displays Stage 9 placeholders for upcoming admin analytics pages.
  - `render_admin_dashboard() -> None`: Enforces `require_admin()`, renders admin sidebar navigation, privacy reminder, Logout button, and active page.
- **Dependencies:** `streamlit`, `config`, `admin_dashboard.overview`, `authentication.auth_utils`, `authentication.logout`, `authentication.role_manager`
- **Called By:** `app.py`

### `data_processing/excel_loader.py`
- **Status:** Implemented (Stage 5)
- **Purpose:** Validates Excel file extension/size, reads all sheets via Pandas (`openpyxl`/`xlrd`), and normalizes emoji-prefixed sheet names to standardized keys.
- **Functions:**
  - `validate_file_metadata(file_name: str, file_size: int) -> tuple[bool, str]`
  - `normalize_sheet_name(raw_name: str) -> str | None`
  - `load_excel_sheets(file_obj, file_name: str) -> tuple[dict[str, DataFrame], dict]`
- **Dependencies:** `re`, `pandas`, `config`
- **Called By:** `user_dashboard/upload.py`

### `data_processing/data_cleaning.py`
- **Status:** Implemented (Stage 5)
- **Purpose:** Normalizes column names (e.g., `"Age Group "` -> `"Age Group"`), trims string whitespace, converts date/numeric/currency columns, and reports missing values and duplicates non-destructively.
- **Functions:**
  - `clean_column_names(df: DataFrame) -> tuple[DataFrame, list[str]]`
  - `clean_sheet_dataframe(sheet_key: str, df: DataFrame) -> tuple[DataFrame, dict]`
  - `clean_all_sheets(dataframes: dict[str, DataFrame]) -> tuple[dict[str, DataFrame], dict]`
- **Dependencies:** `re`, `pandas`
- **Called By:** `user_dashboard/upload.py`

### `data_processing/validation.py`
- **Status:** Implemented (Stage 5)
- **Purpose:** Validates required sheets, required columns, primary key completeness, and builds a human-readable validation summary.
- **Functions:**
  - `validate_workbook(dataframes, loader_meta, cleaning_reports) -> dict`
- **Dependencies:** `pandas`, `config`, `data_processing.data_cleaning`
- **Called By:** `user_dashboard/upload.py`

### `data_processing/relationships.py`
- **Status:** Implemented (Stage 5)
- **Purpose:** Validates all eight primary/foreign-key relationships across the seven healthcare sheets without performing unsafe many-to-many joins.
- **Functions:**
  - `check_foreign_key(child_df, child_col, parent_df, parent_col, label, child_name, parent_name) -> dict`
  - `validate_relationships(dataframes: dict[str, DataFrame]) -> list[dict]`
- **Dependencies:** `pandas`
- **Called By:** `user_dashboard/upload.py`

### `user_dashboard/upload.py`
- **Status:** Implemented (Stage 5)
- **Purpose:** Renders the Excel Dataset Upload workflow (loading, cleaning, validation, relationship checks, session storage, and MongoDB metadata logging) and the user-isolated My Upload History page.
- **Functions:**
  - `render_upload_page() -> None`
  - `render_upload_history_page() -> None`
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.*`, `data_processing.*`, `database.*`
- **Called By:** `user_dashboard/navigation.py`

### `analytics/patient_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes patient demographic KPIs, gender/age-group/blood-type/status distributions, and monthly registration trends.
- **Functions:** `analyze_patients(patient_df: DataFrame) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/visit_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes visit counts, average duration, year/month breakdowns, visit type/status distributions, and monthly visit trends.
- **Functions:** `analyze_visits(visit_df: DataFrame) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/doctor_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes doctor headcount, experience metrics, specialty/department distributions, and per-doctor visit workload without duplicate joins.
- **Functions:** `analyze_doctors(doctor_df: DataFrame, visit_df=None, department_df=None) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/diagnosis_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes top diagnoses, monthly diagnosis trends, and gender/age-group breakdowns via safe many-to-one lookups.
- **Functions:** `analyze_diagnoses(visit_df: DataFrame, patient_df=None, top_n=15) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/treatment_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes treatment counts, average duration, direct/episode costs, types, statuses, and outcomes.
- **Functions:** `analyze_treatments(treatment_df: DataFrame) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/lab_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes strictly descriptive lab test volumes, result distributions, monthly trends, numeric summaries, and ordering doctors.
- **Functions:** `analyze_lab_tests(lab_df: DataFrame, doctor_df=None) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/billing_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes total billed, insurance covered, patient paid, outstanding balance, collection rate, payment statuses, and revenue trends.
- **Functions:** `analyze_billing(billing_df: DataFrame) -> dict`
- **Dependencies:** `pandas`
- **Called By:** Planned for Stage 7 (`user_dashboard/analysis_pages.py`) and Stage 8 (`reports/`)

### `analytics/combined_analysis.py`
- **Status:** Implemented (Stage 6)
- **Purpose:** Computes cross-table insights (visits by age group, workload by specialty, outcomes by treatment type, billing by visit type, lab tests by diagnosis, department visit activity) using pre-aggregated many-to-one joins.
- **Functions:** `analyze_combined(dataframes: dict[str, DataFrame]) -> dict`
- **Dependencies:** `pandas`
- **Called By:** `user_dashboard/analysis_pages.py` and planned for Stage 8 (`reports/`)

### `visualizations/charts.py`
- **Status:** Implemented (Stage 7)
- **Purpose:** Centralized Plotly Express chart builders (`create_bar_chart`, `create_line_chart`, `create_area_chart`, `create_pie_chart`, `create_histogram`, `create_scatter_chart`, `render_chart_or_empty`) using consistent healthcare theme colors.
- **Dependencies:** `pandas`, `plotly`, `streamlit`, `config`
- **Called By:** `user_dashboard/overview.py`, `user_dashboard/analysis_pages.py`, `user_dashboard/customization.py`

### `user_dashboard/filters.py`
- **Status:** Implemented (Stage 7)
- **Purpose:** Renders dynamic multi-select sidebar filters, provides `reset_all_filters()`, and applies filters strictly to DataFrames containing matching fields (`apply_filters()`).
- **Dependencies:** `pandas`, `streamlit`
- **Called By:** `user_dashboard/navigation.py`

### `user_dashboard/analysis_pages.py`
- **Status:** Implemented (Stage 7)
- **Purpose:** Renders all eight interactive analytics views (`render_patient_page`, `render_visit_page`, `render_doctor_page`, `render_diagnosis_page`, `render_treatment_page`, `render_lab_page`, `render_billing_page`, `render_combined_page`) from filtered data.
- **Dependencies:** `pandas`, `streamlit`, `analytics.*`, `authentication.role_manager`, `visualizations.charts`
- **Called By:** `user_dashboard/navigation.py`

### `user_dashboard/customization.py`
- **Status:** Implemented (Stage 7)
- **Purpose:** Safe custom chart builder (`prepare_custom_chart_data`, `render_customization_page`) restricted to whitelisted columns and approved chart types.
- **Dependencies:** `pandas`, `streamlit`, `config`, `authentication.role_manager`, `visualizations.charts`
- **Called By:** `user_dashboard/navigation.py`

### `reports/export_utils.py`
- **Status:** Implemented (Stage 8)
- **Purpose:** Assembles analytical report bundles (`build_report_bundle`), converts tables to CSV bytes (`dataframe_to_csv_bytes`), and exports Plotly charts to PNG bytes via Kaleido (`figure_to_png_bytes`).
- **Dependencies:** `datetime`, `pandas`, `plotly`, `analytics.*`, `visualizations.charts`
- **Called By:** `reports/excel_report.py`, `reports/pdf_report.py`, `user_dashboard/reports_page.py`

### `reports/excel_report.py`
- **Status:** Implemented (Stage 8)
- **Purpose:** Generates formatted multi-sheet OpenPyXL Excel workbooks (`generate_excel_report`) for KPIs, report info/filters, and selected module tables.
- **Dependencies:** `io`, `re`, `pandas`, `openpyxl`, `reports.export_utils`
- **Called By:** `user_dashboard/reports_page.py`

### `reports/pdf_report.py`
- **Status:** Implemented (Stage 8)
- **Purpose:** Generates structured ReportLab PDF reports (`generate_pdf_report`) with title, metadata, filters, observations, KPI table, module tables, and Kaleido chart images.
- **Dependencies:** `io`, `pandas`, `reportlab`, `config`, `reports.export_utils`
- **Called By:** `user_dashboard/reports_page.py`

### `user_dashboard/reports_page.py`
- **Status:** Implemented (Stage 8)
- **Purpose:** Renders the Download Reports UI (`render_reports_page`) supporting complete, module-specific, and filtered downloads in PDF, Excel, CSV, and PNG formats.
- **Dependencies:** `pandas`, `streamlit`, `authentication.role_manager`, `reports.*`
- **Called By:** `user_dashboard/navigation.py`

### `admin_dashboard/user_management.py`
- **Status:** Implemented (Stage 9)
- **Purpose:** Admin user table, search/filter controls, user detail metrics, account activation/deactivation (`update_user_status`), and protected role management (`update_user_role`) with self-lockout and last-active-admin guards plus `admin_logs` auditing.
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.*`, `database.*`
- **Called By:** `admin_dashboard/navigation.py`

### `admin_dashboard/registration_analytics.py`
- **Status:** Implemented (Stage 9)
- **Purpose:** Displays total registrations, daily/weekly/monthly registration charts, and recently registered users (`render_registration_analytics`).
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.role_manager`, `database.mongodb`, `visualizations.charts`
- **Called By:** `admin_dashboard/navigation.py`

### `admin_dashboard/login_analytics.py`
- **Status:** Implemented (Stage 9)
- **Purpose:** Displays successful logins, failed login attempts, logout counts, auth activity trends, top active users, and recent events (`render_login_analytics`).
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.role_manager`, `database.mongodb`, `visualizations.charts`
- **Called By:** `admin_dashboard/navigation.py`

### `admin_dashboard/upload_monitoring.py`
- **Status:** Implemented (Stage 9)
- **Purpose:** Metadata-only dataset upload monitoring (`render_upload_monitoring`) with filters for user, dataset name, status, and date range—never exposing private medical records.
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.role_manager`, `database.mongodb`
- **Called By:** `admin_dashboard/navigation.py`

### `admin_dashboard/platform_analytics.py`
- **Status:** Implemented (Stage 9)
- **Purpose:** Displays dataset upload trends, frequent dataset names, upload success/failure rates, user activity/registration trends, and recent `admin_logs` audit entries (`render_platform_analytics`).
- **Dependencies:** `pandas`, `streamlit`, `pymongo`, `config`, `authentication.role_manager`, `database.mongodb`, `visualizations.charts`
- **Called By:** `admin_dashboard/navigation.py`
