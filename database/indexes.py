"""
MongoDB collection and index initialization for the Healthcare Data Analytics Platform.

Ensures the four required collections exist and creates all performance and
uniqueness indexes defined in `docs/DATABASE_SCHEMA.md`. All operations are
idempotent (safe to run multiple times).
"""

from typing import Dict, List, Optional
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import CollectionInvalid

import config
from database.mongodb import get_database


REQUIRED_COLLECTIONS = [
    config.COLLECTION_USERS,
    config.COLLECTION_LOGIN_LOGS,
    config.COLLECTION_DATASET_UPLOADS,
    config.COLLECTION_ADMIN_LOGS,
]


def ensure_collections(db: Optional[Database] = None) -> List[str]:
    """Create required MongoDB collections if they do not already exist.

    Returns:
        List[str]: Names of collections newly created during this call.
    """
    database = db if db is not None else get_database()
    existing = set(database.list_collection_names())
    created: List[str] = []

    for collection_name in REQUIRED_COLLECTIONS:
        if collection_name not in existing:
            try:
                database.create_collection(collection_name)
                created.append(collection_name)
            except CollectionInvalid:
                # Collection was created concurrently; safe to ignore
                pass

    return created


def create_indexes(db: Optional[Database] = None) -> Dict[str, List[str]]:
    """Create all required indexes across the four MongoDB collections.

    Returns:
        Dict[str, List[str]]: Mapping of collection name to created/verified index names.
    """
    database = db if db is not None else get_database()
    results: Dict[str, List[str]] = {}

    # 1. users collection indexes
    users_col = database[config.COLLECTION_USERS]
    results[config.COLLECTION_USERS] = [
        users_col.create_index(
            [("email", ASCENDING)],
            unique=True,
            name="idx_users_email_unique",
        ),
        users_col.create_index(
            [("created_at", DESCENDING)],
            name="idx_users_created_at_desc",
        ),
        users_col.create_index(
            [("role", ASCENDING), ("account_status", ASCENDING)],
            name="idx_users_role_status",
        ),
    ]

    # 2. login_logs collection indexes
    login_col = database[config.COLLECTION_LOGIN_LOGS]
    results[config.COLLECTION_LOGIN_LOGS] = [
        login_col.create_index(
            [("user_id", ASCENDING), ("timestamp", DESCENDING)],
            name="idx_login_logs_user_ts",
        ),
        login_col.create_index(
            [("timestamp", DESCENDING)],
            name="idx_login_logs_ts_desc",
        ),
    ]

    # 3. dataset_uploads collection indexes
    uploads_col = database[config.COLLECTION_DATASET_UPLOADS]
    results[config.COLLECTION_DATASET_UPLOADS] = [
        uploads_col.create_index(
            [("user_id", ASCENDING), ("uploaded_at", DESCENDING)],
            name="idx_uploads_user_ts",
        ),
        uploads_col.create_index(
            [("uploaded_at", DESCENDING)],
            name="idx_uploads_ts_desc",
        ),
        uploads_col.create_index(
            [("upload_status", ASCENDING)],
            name="idx_uploads_status",
        ),
    ]

    # 4. admin_logs collection indexes
    admin_col = database[config.COLLECTION_ADMIN_LOGS]
    results[config.COLLECTION_ADMIN_LOGS] = [
        admin_col.create_index(
            [("admin_id", ASCENDING), ("timestamp", DESCENDING)],
            name="idx_admin_logs_admin_ts",
        ),
        admin_col.create_index(
            [("target_user_id", ASCENDING)],
            name="idx_admin_logs_target_user",
        ),
    ]

    return results


def initialize_database() -> Dict[str, object]:
    """Verify connection, ensure collections exist, and create all indexes."""
    db = get_database()
    created_collections = ensure_collections(db)
    indexes = create_indexes(db)
    return {
        "database": db.name,
        "all_collections": sorted(db.list_collection_names()),
        "newly_created_collections": created_collections,
        "indexes": indexes,
    }


if __name__ == "__main__":
    try:
        summary = initialize_database()
        print(f"Database initialized: {summary['database']}")
        print(f"Collections present: {summary['all_collections']}")
        print(f"Newly created collections: {summary['newly_created_collections']}")
        for col_name, idx_names in summary["indexes"].items():
            print(f"  - {col_name}: {idx_names}")
    except Exception as exc:
        print(f"[ERROR] Failed to initialize database: {exc}")
