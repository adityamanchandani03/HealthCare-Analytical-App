# Project Workflow — Healthcare Data Analytics Platform

> **Implementation Status:** This document defines the end-to-end operational workflows across all 9 stages. **All 9 stages are implemented.**

---

## 1. End-to-End Application Lifecycle

1. **User Registration:** Visitor opens the Register tab, enters Full Name, Email, Password, and Confirm Password. Inputs are validated, email uniqueness is checked, password is hashed with `bcrypt`, and a new `users` document is saved with `role="user"` and `account_status="active"`.
2. **User Login:** User submits Email and Password on the Login tab.
3. **Authentication Verification:** System looks up the user by email, verifies the `bcrypt` password hash, checks `account_status == "active"`, updates `last_login`, and records `login_success` (or `login_failed`) in `login_logs`.
4. **Role Verification:** `role_manager` inspects the verified role (`user` or `admin`) stored from MongoDB.
5. **Dashboard Routing:** `app.py` routes `user` accounts to `user_dashboard/` and `admin` accounts to `admin_dashboard/`. Every admin page and mutation re-verifies `role == "admin"`.
6. **Excel Dataset Upload:** User uploads a `.xlsx` or `.xls` workbook on the Upload Dataset page. File extension and size are checked against `config.py`.
7. **Sheet & Column Validation:** `excel_loader.py` reads all sheets, normalizes names (mapping emoji-prefixed names like `👤 Patient`), and `validation.py` checks required sheets, columns, IDs, and data types.
8. **Data Cleaning:** `data_cleaning.py` strips whitespace from column names and text fields, converts date and numeric columns, flags duplicates, and summarizes missing values without silently discarding rows.
9. **Data Relationship Validation:** `relationships.py` checks foreign-key alignment across all seven sheets (`Patient`, `Doctor`, `Visit`, `Treatment`, `Lab Test`, `Department`, `Billing`), stores cleaned DataFrames in `st.session_state["healthcare_data"]`, and logs upload metadata to `dataset_uploads`.
10. **Healthcare Analytics:** The eight modules in `analytics/` calculate KPIs and aggregated summaries using proper table grains to avoid duplicate-join errors.
11. **Chart Generation:** `visualizations/charts.py` renders interactive Plotly charts from aggregated outputs.
12. **Interactive Filtering:** `user_dashboard/filters.py` lets users filter by year, month, gender, age group, specialty, department, visit type, diagnosis, payment status, etc., updating KPIs and charts dynamically.
13. **Chart Customization:** `user_dashboard/customization.py` allows users to build safe, custom Plotly charts from whitelisted columns and chart types.
14. **Report Generation:** `reports/` exports filtered KPIs, tables, and charts as PDF (ReportLab + Kaleido), Excel (OpenPyXL), CSV, or PNG.
15. **Admin Monitoring:** Admins monitor platform users, registrations, login activity, and upload metadata (never private patient records) and log every administrative action to `admin_logs`.
16. **Logout:** Clicking Logout writes a `logout` event to `login_logs`, clears `st.session_state` (including `healthcare_data` and filters), and returns to the Login view.

---

## 2. Authentication & Role Routing Flow

```mermaid
flowchart TD
    A["Open Application"] --> B{"Logged In?"}
    B -->|No| C["Show Login / Register View"]
    C -->|Submit Registration| D["Validate Fields + Check Duplicate Email"]
    D -->|Valid| E["Hash Password (bcrypt) + Save role='user'"]
    E --> C
    C -->|Submit Login| F["Find User + Verify bcrypt + Check Active"]
    F -->|Fail| G["Log login_failed + Show Generic Error"]
    F -->|Pass| H["Log login_success + Update last_login + Set Session"]
    B -->|Yes| I
    H --> I{"Verify User Role"}
    I -->|user| J["Route to User Dashboard"]
    I -->|admin| K["Route to Admin Dashboard"]
```

---

## 3. Dataset Upload, Cleaning & Analytics Flow

```mermaid
flowchart TD
    U1["Upload .xlsx or .xls"] --> U2["Validate Extension & File Size"]
    U2 --> U3["Read Workbook & Normalize Sheet Names"]
    U3 --> U4["Clean Columns, Dates, Numerics & Check Duplicates"]
    U4 --> U5["Validate Required Sheets, Columns & Foreign Keys"]
    U5 -->|Invalid| U6["Display Clear Errors + Log 'failed' in dataset_uploads"]
    U5 -->|Valid| U7["Save DataFrames in st.session_state + Log 'success' in dataset_uploads"]
    U7 --> U8["Apply Interactive Filters"]
    U8 --> U9["Run 8 Analytics Modules / Custom Chart Builder"]
    U9 --> U10["Render Plotly Charts & KPI Cards"]
    U10 --> U11["Export Reports (PDF / Excel / CSV / PNG)"]
```

---

## 4. Admin Monitoring & Logout Flow

```mermaid
flowchart LR
    Ad1["Admin Action (e.g. Deactivate User)"] --> Ad2["Verify Admin Role & Last-Admin Guard"]
    Ad2 -->|Allowed| Ad3["Update MongoDB users Collection"]
    Ad3 --> Ad4["Insert Audit Entry into admin_logs"]
    Logout1["User/Admin Clicks Logout"] --> Logout2["Log 'logout' in login_logs"]
    Logout2 --> Logout3["Clear Session, DataFrames & Filters"]
    Logout3 --> Logout4["Redirect to Login Page"]
```
