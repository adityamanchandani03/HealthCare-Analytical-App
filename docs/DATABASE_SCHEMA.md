# Database Schema — Healthcare Data Analytics Platform

> **Implementation Status:** Designed in Stage 1. The `database/` modules (`mongodb.py`, `indexes.py`, `activity_logger.py`) are implemented in Stage 2 and ready for live MongoDB Atlas testing once `MONGODB_URI` is configured in `.env`.

---

## 1. Database Overview

- **Database Engine:** MongoDB Atlas (NoSQL Document Database)
- **Driver:** PyMongo (with `dnspython` for `mongodb+srv://`)
- **Database Name:** `healthcare_analytics` (configurable via `MONGODB_DB_NAME` in `.env`)
- **Timestamp Standard:** All timestamps are stored in **UTC** (`datetime` in ISO/BSON UTC format) and converted to local timezone only for UI display.
- **Privacy Rule:** Patient medical records, diagnoses, lab values, and billing rows are **never** stored in MongoDB. Only user accounts, authentication logs, upload metadata, and admin audit logs are persisted.

---

## 2. Collections Summary

| Collection | Purpose | Primary Writers |
|---|---|---|
| `users` | Registered user accounts, hashed passwords, roles, and account status | `authentication/register.py`, `authentication/admin_setup.py`, `admin_dashboard/user_management.py` |
| `login_logs` | Audit trail of login successes, failed attempts, and logouts | `database/activity_logger.py` |
| `dataset_uploads` | Metadata and validation summaries of Excel uploads | `database/activity_logger.py` |
| `admin_logs` | Audit trail of administrative actions on user accounts | `database/activity_logger.py` |

---

## 3. Detailed Collection Specifications

### A. `users`
Stores authentication credentials and role metadata for every platform account.

| Field | Type | Constraints / Values | Description |
|---|---|---|---|
| `_id` | `ObjectId` | Auto-generated PK | Unique user identifier |
| `full_name` | `string` | Required, trimmed | User's display name |
| `email` | `string` | Required, lowercase, **Unique Index** | Login email address |
| `password_hash` | `string` | Required (bcrypt hash) | Salted bcrypt password digest (never plaintext) |
| `role` | `string` | `"user"` or `"admin"` | Authorization role |
| `account_status` | `string` | `"active"`, `"inactive"`, `"suspended"` | Account access state |
| `created_at` | `datetime` | UTC timestamp | Account registration time |
| `last_login` | `datetime` / `null` | UTC timestamp or `null` | Most recent successful login time |

#### Example `users` Document
```json
{
  "_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c001')",
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@example.com",
  "password_hash": "$2b$12$exampleBcryptHashValueDoNotUseInProduction...",
  "role": "user",
  "account_status": "active",
  "created_at": "2026-03-10T09:15:30Z",
  "last_login": "2026-03-12T14:20:00Z"
}
```

---

### B. `login_logs`
Tracks authentication events for security monitoring and admin login analytics.

| Field | Type | Constraints / Values | Description |
|---|---|---|---|
| `_id` | `ObjectId` | Auto-generated PK | Unique log entry ID |
| `user_id` | `ObjectId` / `null` | References `users._id` (nullable if email unknown) | User associated with the event |
| `email` | `string` | Lowercase email string | Email used during the auth event |
| `event_type` | `string` | `"login_success"`, `"logout"`, `"login_failed"` | Type of authentication event |
| `timestamp` | `datetime` | UTC timestamp | Time the event occurred |

#### Example `login_logs` Document
```json
{
  "_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c101')",
  "user_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c001')",
  "email": "aarav.sharma@example.com",
  "event_type": "login_success",
  "timestamp": "2026-03-12T14:20:00Z"
}
```

---

### C. `dataset_uploads`
Stores metadata about uploaded Excel workbooks without storing patient records.

| Field | Type | Constraints / Values | Description |
|---|---|---|---|
| `_id` | `ObjectId` | Auto-generated PK | Unique upload record ID |
| `user_id` | `ObjectId` | References `users._id` | Owner who uploaded the file |
| `dataset_name` | `string` | Required | Original Excel filename |
| `file_size` | `int` | Bytes (`>= 0`) | Size of uploaded file in bytes |
| `sheet_count` | `int` | `>= 0` | Number of sheets found in the workbook |
| `total_records` | `int` | `>= 0` | Sum of rows across recognized healthcare sheets |
| `upload_status` | `string` | `"success"` or `"failed"` | Validation outcome |
| `uploaded_at` | `datetime` | UTC timestamp | When the upload was processed |
| `validation_summary` | `object` | Structured summary dict | Counts of missing values, duplicates, unmatched IDs, or error reasons |

#### Example `dataset_uploads` Document
```json
{
  "_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c201')",
  "user_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c001')",
  "dataset_name": "synthetic_hospital_data.xlsx",
  "file_size": 4829104,
  "sheet_count": 7,
  "total_records": 51005,
  "upload_status": "success",
  "uploaded_at": "2026-03-12T14:25:10Z",
  "validation_summary": {
    "recognized_sheets": ["patient", "doctor", "visit", "treatment", "lab_test", "department", "billing"],
    "missing_required_columns": [],
    "duplicate_rows_detected": 0,
    "relationship_warnings": 0
  }
}
```

---

### D. `admin_logs`
Records every administrative action for accountability and traceability.

| Field | Type | Constraints / Values | Description |
|---|---|---|---|
| `_id` | `ObjectId` | Auto-generated PK | Unique admin log ID |
| `admin_id` | `ObjectId` | References `users._id` | Admin who performed the action |
| `action` | `string` | e.g., `"activate_user"`, `"deactivate_user"`, `"change_role"` | Action identifier |
| `target_user_id` | `ObjectId` | References `users._id` | User affected by the action |
| `timestamp` | `datetime` | UTC timestamp | Time the administrative change occurred |
| `details` | `object` | Key-value metadata | Previous/new status or role and notes |

#### Example `admin_logs` Document
```json
{
  "_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c301')",
  "admin_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c000')",
  "action": "deactivate_user",
  "target_user_id": "ObjectId('65f1a2b3c4d5e6f7a8b9c001')",
  "timestamp": "2026-03-13T10:05:00Z",
  "details": {
    "previous_status": "active",
    "new_status": "inactive",
    "reason": "Account inactive review"
  }
}
```

---

## 4. Collection Relationships

- `users._id` -> `login_logs.user_id` (One-to-Many)
- `users._id` -> `dataset_uploads.user_id` (One-to-Many)
- `users._id` -> `admin_logs.admin_id` (One-to-Many)
- `users._id` -> `admin_logs.target_user_id` (One-to-Many)

---

## 5. Required MongoDB Indexes

To be created idempotently in `database/indexes.py` during Stage 2:

| Collection | Index Field(s) | Options | Purpose |
|---|---|---|---|
| `users` | `email` | `unique=True` | Prevent duplicate email accounts and speed up login lookups |
| `users` | `created_at` | Descending (`-1`) | Fast registration trend queries |
| `users` | `role`, `account_status` | Compound | Fast active admin counts and user filtering |
| `login_logs` | `user_id`, `timestamp` | Compound (`timestamp: -1`) | Fast per-user login history and counts |
| `login_logs` | `timestamp` | Descending (`-1`) | Fast recent login & active user queries |
| `dataset_uploads` | `user_id`, `uploaded_at` | Compound (`uploaded_at: -1`) | Fast "My Upload History" retrieval |
| `dataset_uploads` | `uploaded_at` | Descending (`-1`) | Admin upload monitoring timeline |
| `dataset_uploads` | `upload_status` | Ascending (`1`) | Fast success/failure filtering |
| `admin_logs` | `admin_id`, `timestamp` | Compound (`timestamp: -1`) | Audit log lookups by admin |
| `admin_logs` | `target_user_id` | Ascending (`1`) | Audit history for a specific user |

---

## 6. Operational Data Flows

1. **Authentication Data Flow:** Registration hashes the password with `bcrypt`, stores the document in `users` with `role="user"`, and prevents duplicate emails via the unique index. Login verifies email, bcrypt hash, and `account_status == "active"`, then updates `users.last_login`.
2. **Login Activity Tracking:** Every successful login, failed login attempt, and logout writes an event to `login_logs` without storing passwords or tokens.
3. **Dataset Upload Metadata:** After Excel validation completes (success or failure), metadata and `validation_summary` are inserted into `dataset_uploads` tied to `user_id`.
4. **Admin Activity Logs:** Before mutating any target user's status or role, `role_manager` verifies admin permissions and last-admin safeguards, updates `users`, and writes an audit record to `admin_logs`.
