"""
MongoDB Atlas connection manager for the Healthcare Data Analytics Platform.

Provides a reusable, cached PyMongo client, database/collection accessors,
and a safe health-check function that never exposes database credentials.
"""

from typing import Optional, Tuple
import certifi
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import ConfigurationError, PyMongoError

import config

# Module-level cached MongoClient so we reuse connection pools across reruns
_client: Optional[MongoClient] = None


def get_mongo_client() -> MongoClient:
    """Return a cached MongoClient connected to the configured MongoDB URI.

    Raises:
        ValueError: If MONGODB_URI is missing in the environment configuration.
        ConnectionError: If the PyMongo client cannot be initialized.
    """
    global _client

    if _client is not None:
        return _client

    uri = config.MONGODB_URI.strip()
    if not uri:
        raise ValueError(
            "MONGODB_URI is not configured. Please add your MongoDB Atlas "
            "connection string to the .env file."
        )

    try:
        client_kwargs = {
            "serverSelectionTimeoutMS": 5000,
            "connectTimeoutMS": 5000,
        }

        # Use certifi's CA bundle for Atlas SRV / TLS connections on Windows
        if uri.startswith("mongodb+srv://") or "tls=true" in uri.lower() or "ssl=true" in uri.lower():
            client_kwargs["tlsCAFile"] = certifi.where()

        _client = MongoClient(uri, **client_kwargs)
        return _client
    except ConfigurationError as exc:
        raise ValueError(f"Invalid MongoDB URI configuration: {exc}") from exc
    except PyMongoError as exc:
        raise ConnectionError("Could not initialize MongoDB client.") from exc


def get_database() -> Database:
    """Return the configured MongoDB database instance."""
    client = get_mongo_client()
    return client[config.MONGODB_DB_NAME]


def get_collection(collection_name: str) -> Collection:
    """Return a specific collection from the application database."""
    db = get_database()
    return db[collection_name]


def check_connection() -> Tuple[bool, str]:
    """Ping MongoDB Atlas to verify live connectivity without leaking secrets.

    Returns:
        Tuple[bool, str]: (True, success_message) or (False, safe_error_message).
    """
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return True, f"Connected successfully to MongoDB database '{config.MONGODB_DB_NAME}'."
    except ValueError as exc:
        return False, str(exc)
    except PyMongoError:
        return (
            False,
            "Unable to connect to MongoDB Atlas. Please verify your URI, "
            "database credentials, and Atlas Network Access IP whitelist.",
        )
    except Exception:
        return False, "An unexpected error occurred while checking MongoDB connectivity."


def close_connection() -> None:
    """Close the cached MongoClient connection if one is open."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


if __name__ == "__main__":
    ok, message = check_connection()
    print(f"[{'OK' if ok else 'ERROR'}] {message}")
