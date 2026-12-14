"""
Reusable activity logging functions for the Healthcare Data Analytics Platform.

Writes structured UTC-timestamped audit events into MongoDB (`login_logs`,
`dataset_uploads`, and `admin_logs`). Never logs passwords, tokens, or
patient medical records.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import PyMongoError

import config
from database.mongodb import get_collection

VALID_LOGIN_EVENTS = {"login_success", "logout", "login_failed"}
VALID_UPLOAD_STATUSES = {"success", "failed"}


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def to_object_id(value: Optional[Union[str, ObjectId]]) -> Optional[ObjectId]:
    """Safely convert a string or ObjectId into a BSON ObjectId, or return None."""
    if value is None:
        return None
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return None
        try:
            return ObjectId(cleaned)
        except InvalidId:
            return None
    return None


def log_login_event(
    user_id: Optional[Union[str, ObjectId]],
    email: str,
    event_type: str,
) -> bool:
    """Record a login_success, logout, or login_failed event in `login_logs`.

    Returns:
        bool: True if the log document was inserted, False otherwise.
    """
    if event_type not in VALID_LOGIN_EVENTS:
        raise ValueError(f"Unsupported login event_type: {event_type}")

    document = {
        "user_id": to_object_id(user_id),
        "email": (email or "").strip().lower(),
        "event_type": event_type,
        "timestamp": utc_now(),
    }

    try:
        collection = get_collection(config.COLLECTION_LOGIN_LOGS)
        collection.insert_one(document)
        return True
    except (PyMongoError, ValueError):
        return False


def log_dataset_upload(
    user_id: Union[str, ObjectId],
    dataset_name: str,
    file_size: int,
    sheet_count: int,
    total_records: int,
    upload_status: str,
    validation_summary: Optional[Dict[str, Any]] = None,
) -> bool:
    """Record dataset upload metadata and validation outcome in `dataset_uploads`.

    Only metadata is persisted; patient/clinical rows are never stored in MongoDB.
    """
    if upload_status not in VALID_UPLOAD_STATUSES:
        raise ValueError(f"Unsupported upload_status: {upload_status}")

    parsed_user_id = to_object_id(user_id)
    if parsed_user_id is None:
        raise ValueError("A valid user_id is required to log a dataset upload.")

    document = {
        "user_id": parsed_user_id,
        "dataset_name": (dataset_name or "unknown.xlsx").strip(),
        "file_size": max(0, int(file_size)),
        "sheet_count": max(0, int(sheet_count)),
        "total_records": max(0, int(total_records)),
        "upload_status": upload_status,
        "uploaded_at": utc_now(),
        "validation_summary": validation_summary or {},
    }

    try:
        collection = get_collection(config.COLLECTION_DATASET_UPLOADS)
        collection.insert_one(document)
        return True
    except (PyMongoError, ValueError):
        return False


def log_admin_action(
    admin_id: Union[str, ObjectId],
    action: str,
    target_user_id: Optional[Union[str, ObjectId]] = None,
    details: Optional[Dict[str, Any]] = None,
) -> bool:
    """Record an administrative action in `admin_logs` for accountability."""
    parsed_admin_id = to_object_id(admin_id)
    if parsed_admin_id is None:
        raise ValueError("A valid admin_id is required to log an admin action.")

    document = {
        "admin_id": parsed_admin_id,
        "action": (action or "").strip(),
        "target_user_id": to_object_id(target_user_id),
        "timestamp": utc_now(),
        "details": details or {},
    }

    try:
        collection = get_collection(config.COLLECTION_ADMIN_LOGS)
        collection.insert_one(document)
        return True
    except (PyMongoError, ValueError):
        return False
