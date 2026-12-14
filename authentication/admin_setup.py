"""
Protected initial administrator setup script for the Healthcare Data Analytics Platform.

Admin accounts cannot be created through public registration. This module
creates the initial administrator using environment variables from `.env`
(`INITIAL_ADMIN_NAME`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`).
"""

from typing import Optional, Tuple
from pymongo.errors import DuplicateKeyError, PyMongoError

import config
from authentication.auth_utils import (
    hash_password,
    normalize_email,
    validate_email,
    validate_full_name,
    validate_password,
)
from database.activity_logger import utc_now
from database.indexes import initialize_database
from database.mongodb import get_collection


def create_initial_admin(
    full_name: Optional[str] = None,
    email: Optional[str] = None,
    password: Optional[str] = None,
) -> Tuple[bool, str]:
    """Create the initial administrator account if none exists yet.

    Reads credentials from `.env` via `config` when arguments are omitted.
    Returns:
        Tuple[bool, str]: (success, status_message) without exposing secrets.
    """
    admin_name = (full_name if full_name is not None else config.INITIAL_ADMIN_NAME).strip()
    admin_email = normalize_email(email if email is not None else config.INITIAL_ADMIN_EMAIL)
    admin_password = password if password is not None else config.INITIAL_ADMIN_PASSWORD

    ok, msg = validate_full_name(admin_name)
    if not ok:
        return False, f"Initial admin name invalid: {msg}"

    ok, msg = validate_email(admin_email)
    if not ok:
        return False, f"Initial admin email invalid: {msg}"

    ok, msg = validate_password(admin_password)
    if not ok:
        return False, f"Initial admin password invalid: {msg}"

    try:
        # Ensure collections and unique indexes exist before inserting
        initialize_database()
        users_col = get_collection(config.COLLECTION_USERS)

        existing_by_email = users_col.find_one({"email": admin_email})
        if existing_by_email is not None:
            if existing_by_email.get("role") == "admin":
                return True, f"Initial admin account already exists for '{admin_email}'."
            return (
                False,
                f"Cannot create admin: '{admin_email}' already belongs to a non-admin account.",
            )

        active_admin_count = users_col.count_documents(
            {"role": "admin", "account_status": "active"}
        )
        if active_admin_count > 0:
            return (
                False,
                "An active administrator account already exists. Use Admin User Management for additional changes.",
            )

        admin_document = {
            "full_name": admin_name,
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "role": "admin",
            "account_status": "active",
            "created_at": utc_now(),
            "last_login": None,
        }

        users_col.insert_one(admin_document)
        return True, f"Initial administrator account created successfully for '{admin_email}'."
    except DuplicateKeyError:
        return False, "An account with this email already exists."
    except ValueError as exc:
        return False, str(exc)
    except PyMongoError:
        return False, "Failed to create initial admin due to a database error."


if __name__ == "__main__":
    ok, message = create_initial_admin()
    print(f"[{'OK' if ok else 'ERROR'}] {message}")
