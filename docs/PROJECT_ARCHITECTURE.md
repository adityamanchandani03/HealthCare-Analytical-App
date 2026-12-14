# Project Architecture — Healthcare Data Analytics Platform

> **Implementation Status Note:** This document describes the complete architecture of the **Healthcare Data Analytics Platform**. **All 9 stages (Setup, MongoDB Layer, Authentication, Role-Based Dashboards, Excel Processing, Eight Analytics Modules, Plotly Visualizations/Filters/Customization, Report Generation, and Admin Analytics)** are implemented.

---

## 1. Project Introduction and Objectives

The **Healthcare Data Analytics Platform** is a modular, role-based web application built with Python and Streamlit. It enables users to upload multi-sheet healthcare Excel workbooks, validate and clean clinical and operational records in memory, explore interactive visualizations across eight analytical domains, customize charts safely, and export analytical reports (PDF, Excel, CSV, and PNG).

### Primary Objectives
1. **Self-Service Healthcare Analytics:** Allow authenticated users to analyze patient demographics, visits, doctors, diagnoses, treatments, lab tests, billing, and cross-table insights without writing code.
2. **Data Integrity & Relationship Safety:** Validate seven interconnected healthcare sheets and prevent misleading totals caused by naive many-to-many table joins.
3. **Privacy-First Learning Architecture:** Keep uploaded healthcare datasets strictly inside the authenticated user's Streamlit session memory rather than storing private patient records in MongoDB.
4. **Role-Based Platform Governance:** Provide a separate Admin Dashboard that monitors user registrations, login activity, and dataset upload metadata without exposing private medical data.
5. **Clean Modular Design:** Separate database, authentication, data processing, analytics, visualization, UI dashboards, and report generation into dedicated Python packages.

---

## 2. Technology Stack and Purpose

| Technology | Purpose in Platform |
|---|---|
| **Python** | Core programming language for all modules |
| **Streamlit** | Interactive web UI, sidebar navigation, forms, and session state |
| **Pandas** | Reading Excel sheets, cleaning data, filtering, and aggregations |
| **NumPy** | Numerical calculations and statistical aggregations |
| **Plotly** | Interactive, responsive charts and visualizations |
| **MongoDB Atlas** | Cloud NoSQL database for user accounts, login logs, upload metadata, and admin logs |
| **PyMongo** | Python driver to connect and query MongoDB Atlas |
| **dnspython** | DNS resolution required by `mongodb+srv://` Atlas connection strings |
| **bcrypt** | Secure one-way password hashing and verification |
| **python-dotenv** | Loading secrets and configuration from `.env` safely |
| **OpenPyXL** | Reading `.xlsx` workbooks and writing formatted Excel reports |
| **xlrd** | Reading legacy `.xls` Excel workbooks via Pandas |
| **ReportLab** | Generating structured multi-section PDF reports |
| **Kaleido** | Exporting Plotly figures into static PNG images for downloads and PDF embedding |

---

## 3. Complete Project Folder Structure

```text
healthcare_analytics/
│
├── app.py                          # Application entry point & page routing
├── config.py                       # Centralized environment & constant configuration
├── requirements.txt                # Python package dependencies
├── .env                            # Local secrets (ignored by Git)
├── .env.example                    # Safe environment variable template
├── .gitignore                      # Git exclusion rules
│
├── docs/                           # Technical & progress documentation
│   ├── PROJECT_ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── PROJECT_WORKFLOW.md
│   ├── API_AND_MODULES.md
│   └── DEVELOPMENT_PROGRESS.md
│
├── database/                       # MongoDB connection, indexes & activity logging (Stage 2+)
│   ├── __init__.py
│   ├── mongodb.py
│   ├── indexes.py
│   └── activity_logger.py
│
├── authentication/                 # Registration, login, logout & RBAC (Stage 3+)
│   ├── __init__.py
│   ├── auth_utils.py
│   ├── register.py
│   ├── login.py
│   ├── logout.py
│   ├── role_manager.py
│   └── admin_setup.py
│
├── data_processing/                # Excel loading, cleaning, validation & relationships (Stage 5)
│   ├── __init__.py
│   ├── excel_loader.py
│   ├── data_cleaning.py
│   ├── validation.py
│   └── relationships.py
│
├── analytics/                      # Eight domain analytics modules (Stage 6)
│   ├── __init__.py
│   ├── patient_analysis.py
│   ├── visit_analysis.py
│   ├── doctor_analysis.py
│   ├── diagnosis_analysis.py
│   ├── treatment_analysis.py
│   ├── lab_analysis.py
│   ├── billing_analysis.py
│   └── combined_analysis.py
│
├── visualizations/                 # Reusable Plotly chart builders (Stage 7)
│   ├── __init__.py
│   └── charts.py
│
├── user_dashboard/                 # User-facing dashboard pages & filters (Stage 4, 5, 7)
│   ├── __init__.py
│   ├── overview.py
│   ├── navigation.py
│   ├── filters.py
│   ├── upload.py
│   ├── analysis_pages.py
│   └── customization.py
│
├── admin_dashboard/                # Admin monitoring & user management pages (Stage 4, 9)
│   ├── __init__.py
│   ├── overview.py
│   ├── navigation.py
│   ├── user_management.py
│   ├── registration_analytics.py
│   ├── login_analytics.py
│   ├── upload_monitoring.py
│   └── platform_analytics.py
│
├── reports/                        # PDF, Excel, CSV, PNG report exporters (Stage 8)
│   ├── __init__.py
│   ├── pdf_report.py
│   ├── excel_report.py
│   └── export_utils.py
│
└── assets/                         # Static visual assets (logo, etc.)
    └── logo.png
```

---

## 4. Overall System Architecture

The application follows a layered modular architecture inside a single Streamlit runtime:

- **Presentation Layer (`app.py`, `user_dashboard/`, `admin_dashboard/`):** Renders pages, collects user inputs, displays KPIs, charts, and download buttons.
- **Security & Access Layer (`authentication/`):** Handles bcrypt password hashing, session creation/cleanup, and server-side role verification.
- **Data Processing Layer (`data_processing/`):** Reads uploaded Excel workbooks, normalizes sheet/column names, cleans types, validates schemas, and checks foreign-key integrity.
- **Analytics & Visualization Layer (`analytics/`, `visualizations/`):** Computes pure-Pandas/NumPy domain metrics and converts outputs into consistent Plotly charts.
- **Reporting Layer (`reports/`):** Packages filtered KPIs, tables, and chart images into PDF, Excel, CSV, and PNG downloads.
- **Persistence & Audit Layer (`database/`):** Connects to MongoDB Atlas to persist user accounts, login events, upload metadata, and administrative audit logs.

```mermaid
flowchart TD
    User["User or Admin (Browser)"] --> Streamlit["Streamlit App (app.py)"]
    Streamlit --> Auth["Authentication & Role Manager (authentication/)"]
    Auth --> DB["MongoDB Atlas (database/)"]
    Auth -->|Role: user| UserDash["User Dashboard (user_dashboard/)"]
    Auth -->|Role: admin| AdminDash["Admin Dashboard (admin_dashboard/)"]

    UserDash --> Processing["Data Processing (data_processing/)"]
    Processing --> SessionMem["Session Memory (st.session_state)"]
    SessionMem --> Analytics["8 Analytics Modules (analytics/)"]
    Analytics --> Viz["Plotly Visualizations (visualizations/)"]
    Analytics --> Reports["Report Exporters (reports/)"]
    Processing -->|Metadata Only| DB

    AdminDash --> DB
```

---

## 5. User Dashboard Architecture

*(Planned across Stages 4–8)*

The User Dashboard operates exclusively on the healthcare DataFrames stored in the authenticated user's `st.session_state["healthcare_data"]` and metadata from MongoDB for their own upload history.

- **Navigation (`user_dashboard/navigation.py`):** Sidebar menu routing between Overview, Upload Dataset, 8 Analytics views, Customize Charts, Download Reports, and My Upload History.
- **Overview (`user_dashboard/overview.py`):** Displays top-level KPI cards (Patients, Visits, Doctors, Treatments, Lab Tests, Billed Amount) and summary charts when data is loaded.
- **Upload (`user_dashboard/upload.py`):** Handles `.xlsx`/`.xls` upload, calls `data_processing/`, displays validation summary, and stores cleaned DataFrames in session memory.
- **Filters (`user_dashboard/filters.py`):** Shared multi-select sidebar/page filters (Year, Month, Gender, Age Group, Specialty, Department, Visit Type, Diagnosis, Payment Status, etc.) applied safely only to tables containing matching columns.
- **Analysis Pages (`user_dashboard/analysis_pages.py`):** Connects filtered DataFrames to the eight `analytics/` modules and `visualizations/charts.py`.
- **Customization (`user_dashboard/customization.py`):** Whitelisted column/chart builder allowing users to choose chart type, axes, sorting, and Top N without executing arbitrary code.

```mermaid
flowchart LR
    U["Authenticated User"] --> Nav["User Sidebar Navigation"]
    Nav --> Upload["Upload Dataset"]
    Upload --> Clean["Load, Clean & Validate"]
    Clean --> Mem["st.session_state['healthcare_data']"]
    Mem --> Filters["Interactive Filters"]
    Filters --> Overview["Overview KPIs"]
    Filters --> Modules["8 Analytics Pages"]
    Filters --> Custom["Customize Charts"]
    Modules --> Reports["Download Reports (PDF/Excel/CSV/PNG)"]
    Nav --> History["My Upload History (MongoDB metadata)"]
```

---

## 6. Admin Dashboard Architecture

*(Planned across Stages 4 and 9)*

The Admin Dashboard is strictly isolated from patient medical records. It reads only administrative and operational collections (`users`, `login_logs`, `dataset_uploads`, `admin_logs`).

- **Admin Overview (`admin_dashboard/overview.py`):** KPI cards for total users, active users (e.g., login within 30 days), total logins, total uploads, successful uploads, and failed uploads.
- **User Management (`admin_dashboard/user_management.py`):** Search/filter users, inspect metadata, activate/deactivate accounts, and manage roles with safeguards against self-lockout or removing the last active admin.
- **Registration Analytics (`admin_dashboard/registration_analytics.py`):** Daily/weekly/monthly registration trends and recent signups.
- **Login Analytics (`admin_dashboard/login_analytics.py`):** Successful logins, failed attempts, logouts, trends, and most active users.
- **Upload Monitoring (`admin_dashboard/upload_monitoring.py`):** Metadata-only monitoring of dataset names, sizes, sheet counts, record counts, statuses, and validation summaries.
- **Platform Analytics (`admin_dashboard/platform_analytics.py`):** Aggregate usage patterns, upload success rates, and popular dataset names.

```mermaid
flowchart TD
    A["Authenticated Admin"] --> Verify["Verify Role == admin"]
    Verify --> AdminNav["Admin Sidebar Navigation"]
    AdminNav --> AOver["Admin Overview KPIs"]
    AdminNav --> UserMgmt["User Management"]
    AdminNav --> RegAn["Registration Analytics"]
    AdminNav --> LoginAn["Login Activity Analytics"]
    AdminNav --> UpMon["Dataset Upload Monitoring (Metadata Only)"]
    AdminNav --> PlatAn["Platform Usage Analytics"]
    UserMgmt -->|Every Change Logged| AdminLogs["MongoDB: admin_logs"]
```

---

## 7. Authentication and Role-Based Access Control (RBAC)

*(Planned in Stage 3 & Stage 4)*

1. **Public Registration:** Always assigns `role = "user"` and `account_status = "active"`. Email uniqueness is enforced with a unique MongoDB index. Passwords are hashed using `bcrypt` with per-password salts.
2. **Initial Admin Setup:** Created via a protected setup module (`authentication/admin_setup.py`) reading credentials from `.env` (`INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`), never via public signup.
3. **Login Verification:** Looks up user by normalized lowercase email, checks `bcrypt.checkpw()`, verifies `account_status == "active"`, updates `last_login`, and records `login_success` (or `login_failed`) in `login_logs`.
4. **Role Enforcement:** Every protected page and admin action re-checks the user's verified role from session/MongoDB rather than relying on hidden UI links.
5. **Logout Cleanup:** Logs `logout`, clears authentication state, clears `healthcare_data`, and resets filters so no user data leaks into subsequent sessions.

```mermaid
flowchart TD
    Start["Visit App"] --> CheckAuth{"Authenticated in Session?"}
    CheckAuth -->|No| AuthPages["Login / Register Page"]
    AuthPages -->|Register| CreateUser["Validate + bcrypt Hash + role='user'"]
    CreateUser --> MongoUsers["Insert into users collection"]
    AuthPages -->|Login| VerifyCreds["Verify Email + bcrypt + account_status"]
    VerifyCreds -->|Invalid or Inactive| LogFail["Log login_failed & Show Safe Error"]
    VerifyCreds -->|Valid| SetSession["Set Session + Update last_login + Log login_success"]
    CheckAuth -->|Yes| RoleCheck
    SetSession --> RoleCheck{"Check Verified Role"}
    RoleCheck -->|role == 'admin'| AdminDash["Render Admin Dashboard"]
    RoleCheck -->|role == 'user'| UserDash["Render User Dashboard"]
```

---

## 8. MongoDB Database Architecture

*(Planned in Stage 2; see [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) for full details)*

- **Database Name:** `healthcare_analytics`
- **Collections:**
  - `users`: Account profiles, bcrypt password hashes, roles (`admin` / `user`), statuses (`active` / `inactive` / `suspended`), and timestamps.
  - `login_logs`: Audit trail of `login_success`, `logout`, and `login_failed` events.
  - `dataset_uploads`: Upload metadata (`dataset_name`, `file_size`, `sheet_count`, `total_records`, `upload_status`, `validation_summary`). Never stores medical rows.
  - `admin_logs`: Audit trail of every admin action (`admin_id`, `action`, `target_user_id`, `timestamp`, `details`).

```mermaid
erDiagram
    USERS ||--o{ LOGIN_LOGS : "generates"
    USERS ||--o{ DATASET_UPLOADS : "uploads metadata"
    USERS ||--o{ ADMIN_LOGS : "performs (admin_id)"
    USERS ||--o{ ADMIN_LOGS : "targeted by (target_user_id)"

    USERS {
        ObjectId _id
        string full_name
        string email
        string password_hash
        string role
        string account_status
        datetime created_at
        datetime last_login
    }
    LOGIN_LOGS {
        ObjectId _id
        ObjectId user_id
        string email
        string event_type
        datetime timestamp
    }
    DATASET_UPLOADS {
        ObjectId _id
        ObjectId user_id
        string dataset_name
        int file_size
        int sheet_count
        int total_records
        string upload_status
        datetime uploaded_at
        dict validation_summary
    }
    ADMIN_LOGS {
        ObjectId _id
        ObjectId admin_id
        string action
        ObjectId target_user_id
        datetime timestamp
        dict details
    }
```

---

## 9. Excel Upload Process

*(Planned in Stage 5)*

1. User uploads a `.xlsx` or `.xls` workbook through Streamlit's file uploader.
2. Size and extension checks run against `config.py` limits (`MAX_UPLOAD_SIZE_MB`, `ALLOWED_EXCEL_EXTENSIONS`).
3. `excel_loader.py` reads all sheets with Pandas/OpenPyXL (or xlrd) and normalizes sheet names (handling whitespace and emoji prefixes).
4. Extra sheets or extra columns do not cause rejection.
5. Results proceed to cleaning, schema validation, and relationship verification before entering session state.
6. Upload outcome (`success` or `failed`) and summary metadata are logged to `dataset_uploads` in MongoDB.

---

## 10. Data Cleaning and Validation Process

*(Planned in Stage 5)*

- **`data_cleaning.py`:** Trims leading/trailing whitespace in column names (e.g., `"Age Group "` becomes `"Age Group"`) and string fields, parses dates cleanly, converts numeric/currency fields, detects duplicate rows, and reports missing values transparently without silently deleting or fabricating data.
- **`validation.py`:** Confirms presence of required sheets and minimum required columns per sheet, verifies non-empty ID columns and data types, and builds a human-readable validation summary.

```mermaid
flowchart TD
    File["Uploaded Excel (.xlsx / .xls)"] --> ExtCheck["Validate Extension & Size"]
    ExtCheck --> Load["Read All Sheets (excel_loader.py)"]
    Load --> NormSheets["Normalize Sheet Names (Map Emoji Sheets)"]
    NormSheets --> Clean["Trim Column Names, Parse Dates/Numbers, Detect Duplicates (data_cleaning.py)"]
    Clean --> Validate["Check Required Sheets, Columns & Types (validation.py)"]
    Validate -->|Failed| ShowErr["Show Clear Errors + Log Failed Upload"]
    Validate -->|Passed| RelCheck["Validate Foreign Keys (relationships.py)"]
    RelCheck --> Store["Store DataFrames in st.session_state + Log Success Metadata"]
```

---

## 11. Relationships Between the Seven Healthcare Sheets

*(Planned in Stage 5 & Stage 6)*

The workbook consists of seven relational sheets:

1. `👤 Patient` (Primary Key: `Patient ID`)
2. `👨‍⚕️ Doctor` (Primary Key: `Doctor ID`, Foreign Key: `Department ID`)
3. `🏢 Department` (Primary Key: `Department ID`)
4. `🏥 Visit` (Primary Key: `Visit ID`, Foreign Keys: `Patient ID`, `Doctor ID`)
5. `💊 Treatment` (Primary Key: `Treatment ID`, Foreign Key: `Visit ID`)
6. `🧪 Lab Test` (Primary Key: `Lab Result ID`, Foreign Keys: `Visit ID`, `Ordered By (Doctor ID)`)
7. `💳 Billing` (Primary Key: `Bill ID`, Foreign Keys: `Visit ID`, `Patient ID`)

### Avoiding Join Multiplication
A single `Visit ID` may link to multiple `Treatment` rows, multiple `Lab Test` rows, and multiple `Billing` rows. Merging all seven tables into one giant DataFrame would duplicate visit/billing/treatment rows and inflate sums. Therefore:
- `relationships.py` validates foreign-key coverage and flags orphan IDs.
- Each analytics module aggregates from the correct grain (fact table) first, or performs targeted 1-to-1 / pre-aggregated lookups before joining.

---

## 12. Eight Analytics Modules and Responsibilities

*(Planned in Stage 6)*

| Module | Primary Sheet(s) | Key Responsibilities |
|---|---|---|
| `patient_analysis.py` | Patient | Total patients, gender, age distribution, age groups, blood types, status, registration trends |
| `visit_analysis.py` | Visit | Visit volume by year/month, visit type, visit status, average duration, time trends |
| `doctor_analysis.py` | Doctor, Department, Visit | Doctor counts by specialty/department, experience distribution, visit workload per doctor |
| `diagnosis_analysis.py` | Visit, Patient | Top diagnoses, diagnosis trends over time, diagnosis breakdown by gender and age group |
| `treatment_analysis.py` | Treatment | Treatment types, common treatments, statuses, outcomes, duration, direct & total episode costs |
| `lab_analysis.py` | Lab Test, Doctor | Total tests, common tests, result distributions, trends, numeric values, ordering doctors (descriptive only) |
| `billing_analysis.py` | Billing | Billed amount, insurance coverage, patient paid, outstanding balance, payment status, revenue trends |
| `combined_analysis.py` | Multi-table (safe joins) | Visits by age group, workload by specialty, outcomes by type, billing by visit type, department activity |

---

## 13. Plotly Visualization Architecture

*(Planned in Stage 7)*

- All charts are created through centralized helper functions in `visualizations/charts.py` using `plotly.express` and `plotly.graph_objects`.
- A consistent medical color palette from `config.py` (`THEME_COLORS`) ensures visual uniformity across all pages.
- Chart helpers handle empty DataFrames gracefully by displaying informative messages instead of crashing.
- Figures can be rendered interactively in Streamlit (`st.plotly_chart(..., use_container_width=True)`) and passed directly to Kaleido for PNG export.

---

## 14. Interactive Filters and Chart Customization

*(Planned in Stage 7)*

- **Interactive Filters (`user_dashboard/filters.py`):** Dynamically builds filter options from the currently loaded dataset, supports multi-select filtering, shows filtered row counts, offers a one-click Reset Filters button, and applies filters only to DataFrames that actually contain the filtered column.
- **Chart Customization (`user_dashboard/customization.py`):** Lets users pick an analysis dataset/module, valid columns, chart type (Bar, Horizontal Bar, Line, Pie, Donut, Scatter, Area, Table), custom title, X/Y axes, sorting, and Top N slice. Only whitelisted column names are allowed—no dynamic `eval`, `exec`, or user-supplied code is ever executed.

---

## 15. Report Generation and Download Process

*(Planned in Stage 8)*

- **PDF (`reports/pdf_report.py`):** Uses ReportLab to assemble title banner, dataset name, timestamp, active filters, KPI summary, key observations, tables, and Kaleido-rendered chart images.
- **Excel (`reports/excel_report.py`):** Uses Pandas and OpenPyXL to export multi-sheet analytical summaries.
- **CSV & PNG (`reports/export_utils.py`):** Exports individual analytical tables as CSV and individual Plotly charts as PNG bytes via Kaleido, with graceful fallback error messages if an export fails.

---

## 16. User Data Isolation and Privacy

- **In-Memory Healthcare Data:** Uploaded Excel datasets live strictly inside `st.session_state["healthcare_data"]` for the current user session.
- **No Medical Records in MongoDB:** MongoDB only stores account details, login events, upload metadata, and admin logs.
- **Session Cleanup on Logout:** Logging out deletes all healthcare DataFrames, active filters, and user session keys.
- **Upload History Isolation:** Users can query `dataset_uploads` filtered strictly by their own `user_id`.
- **Learning Version Limitation:** Streamlit `st.session_state` is held in server process memory per active browser session. While clean and practical for an academic/portfolio app, production multi-tenant deployments requiring persistent datasets across restarts, horizontal scaling, or HIPAA/GDPR compliance would need encrypted object storage, external session stores, HTTPS termination, and formal security audits.

---

## 17. Admin Activity Monitoring

*(Planned in Stage 2, 3, and 9)*

- `database/activity_logger.py` records registration, login, logout, upload metadata, and admin actions with UTC timestamps.
- Admins view aggregated user behavior, login frequency, and upload success/failure metrics.
- Every administrative status or role change writes an immutable audit entry to `admin_logs`.
- Guardrails prevent an admin from deactivating/demoting themselves or removing the last active administrator.

---

## 18. Application Execution and Deployment Architecture

- **Local Execution:** Runs inside a dedicated Python virtual environment (`venv`) via `streamlit run app.py`.
- **Configuration:** Environment variables loaded from `.env` (excluded from Git via `.gitignore`).
- **Database Hosting:** Connects to MongoDB Atlas over TLS (`mongodb+srv://`) using credentials from `.env`.
- **Deployment Readiness:** Compatible with Streamlit Community Cloud or containerized Python hosting using `requirements.txt` and platform secret managers in place of `.env`.
