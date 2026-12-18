"""MongoDB connection management and index bootstrap."""
import os
import threading
from typing import Optional

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

DEFAULT_MONGODB_URI = "mongodb://localhost:27017/?directConnection=true"
DEFAULT_MONGODB_DATABASE = "discovery"

# Collection names (single source of truth for the infrastructure layer)
NOTEBOOKS = "notebooks"
SOURCES = "sources"
OUTPUTS = "outputs"
USERS = "users"
REFRESH_TOKENS = "refresh_tokens"

_client: Optional[MongoClient] = None
_lock = threading.Lock()


def get_mongodb_uri() -> str:
    """Connection string from MONGODB_URI (read at call time so .env is honored)."""
    return os.getenv("MONGODB_URI", DEFAULT_MONGODB_URI)


def get_database_name() -> str:
    """Database name from MONGODB_DATABASE."""
    return os.getenv("MONGODB_DATABASE", DEFAULT_MONGODB_DATABASE)


def get_client() -> MongoClient:
    """
    Return the process-wide MongoClient.

    MongoClient is thread-safe and maintains its own connection pool, so a
    single lazily-created instance is shared by every repository and provider.
    """
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                _client = MongoClient(
                    get_mongodb_uri(),
                    uuidRepresentation="standard",
                    serverSelectionTimeoutMS=int(os.getenv("MONGODB_TIMEOUT_MS", "5000")),
                )
    return _client


def get_database() -> Database:
    """FastAPI-friendly accessor for the application database."""
    return get_client()[get_database_name()]


def close_client() -> None:
    """Close the shared client (application shutdown / tests)."""
    global _client
    with _lock:
        if _client is not None:
            _client.close()
            _client = None


def create_indexes(database: Optional[Database] = None) -> None:
    """
    Create the indexes the application relies on. Idempotent.

    MongoDB creates collections lazily, so there is no schema to migrate;
    indexes are the only structural setup required.
    """
    db = database if database is not None else get_database()

    db[NOTEBOOKS].create_index([("created_by", ASCENDING)])
    db[NOTEBOOKS].create_index([("tags", ASCENDING)])
    db[NOTEBOOKS].create_index([("name_lower", ASCENDING)])

    db[SOURCES].create_index([("notebook_id", ASCENDING), ("deleted_at", ASCENDING)])
    db[SOURCES].create_index([("notebook_id", ASCENDING), ("content_hash", ASCENDING)])
    db[SOURCES].create_index([("created_by", ASCENDING)])

    db[OUTPUTS].create_index([("notebook_id", ASCENDING)])
    db[OUTPUTS].create_index([("created_by", ASCENDING)])

    db[USERS].create_index([("email", ASCENDING)], unique=True)

    db[REFRESH_TOKENS].create_index([("token_hash", ASCENDING)], unique=True)
    db[REFRESH_TOKENS].create_index([("user_id", ASCENDING)])


def init_db() -> None:
    """Initialize the database. Call on application startup."""
    create_indexes()


def drop_database() -> None:
    """
    Drop the entire application database.

    CAUTION: deletes all data. Use only for testing/development.
    """
    get_client().drop_database(get_database_name())
